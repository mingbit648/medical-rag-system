"""
LegalRagService — 法律辅助咨询 RAG 引擎入口 (facade)。

所有子功能已拆分为独立模块：
  - text_utils   : 文本处理工具 + ChunkRecord
  - embedder     : EmbeddingService
  - doc_ingestion: 文档导入
  - chunker      : 文本分块
  - retriever    : BM25/向量检索 + RRF 融合 + Cross-Encoder 重排序
  - generator    : 引用构建 + LLM 调用 + prompt 组装

本文件仅保留 LegalRagService 类作为 facade 编排各模块。
外部 router 仍通过 `from app.core.rag_engine import engine` 调用。
"""

import hashlib
import json
import logging
import mimetypes
import shutil
import threading
import uuid
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
from rank_bm25 import BM25Okapi

from app.core.case_profile import extract_case_profile_patch, get_case_profile_summary
from app.core.chat_intent import classify_query_intent, resolve_response_mode, should_title_from_query
from app.core.config import settings
from app.core.labor_workflow import build_labor_workflow_payload, get_workflow_category_weight
from app.repositories import PgRepository
from app.services import AuthService, SessionService

from .text_utils import ChunkRecord, PRONOUN_REF_PATTERN, now_iso, tokenize
from .embedder import EmbeddingService
from .doc_ingestion import import_document
from .chunker import CHUNK_STRATEGY_VERSION, chunk_text
from .retriever import rank_bm25, rank_dense, rrf_fusion, rerank
from .generator import make_citation, generate_answer, generate_answer_stream
from .rag_engine_admin import LegalRagAdminMixin
from .rag_engine_chat import LegalRagChatMixin
from .rag_engine_experiment import LegalRagExperimentMixin
from .rag_engine_retrieve import LegalRagRetrieveMixin

try:
    import chromadb
except Exception:  # pragma: no cover
    chromadb = None

logger = logging.getLogger(__name__)


class LegalRagService(LegalRagAdminMixin, LegalRagRetrieveMixin, LegalRagChatMixin, LegalRagExperimentMixin):
    def __init__(self, default_chunk_size: int = 800, default_chunk_overlap: int = 200):
        self.default_chunk_size = default_chunk_size
        self.default_chunk_overlap = default_chunk_overlap

        # 数据库：使用 PostgreSQL
        self.repo = PgRepository(settings.DATABASE_URL)
        self.auth_service = AuthService(self.repo)
        self.session_service = SessionService(self.repo)

        self._lock = threading.RLock()
        self.chunk_lookup: Dict[str, ChunkRecord] = {}
        self.chunk_terms: Dict[str, List[str]] = {}
        self.doc_chunk_ids: Dict[str, List[str]] = {}
        self.chunk_kb_ids: Dict[str, str] = {}
        self.kb_chunk_ids: Dict[str, List[str]] = {}
        self.vector_chunk_index: Dict[str, int] = {}

        self.bm25_enabled = True
        self.vector_enabled = True
        self.bm25_index: Optional[BM25Okapi] = None
        self.bm25_chunk_ids: List[str] = []

        self.embedding_service = EmbeddingService(settings.EMBED_MODEL_NAME)
        self.vector_chunk_ids: List[str] = []
        self.vector_matrix = np.zeros((0, 1), dtype=np.float32)

        self.chroma_client: Optional[Any] = None
        self.chroma_collection: Optional[Any] = None
        self._init_chroma()

        self.cross_encoder_model_name = settings.RERANK_MODEL_NAME
        self._cross_encoder_state: dict = {"model": None, "disabled": False}

        self._bootstrap_security_model()
        self._reload_index_cache()

    def _bootstrap_security_model(self) -> None:
        admin_user = self.auth_service.ensure_bootstrap_admin()
        system_kb = self.auth_service.create_system_knowledge_base(admin_user["user_id"])
        self.auth_service.migrate_legacy_data(system_kb_id=system_kb["kb_id"], admin_user_id=admin_user["user_id"])

    def _data_root(self) -> Path:
        return Path(settings.DATA_DIR)

    def _resolve_doc_file_path(self, doc: Dict[str, Any]) -> Optional[Path]:
        relative_path = (doc.get("file_path") or "").strip()
        if not relative_path:
            return None
        path = Path(relative_path)
        return path if path.is_absolute() else self._data_root() / path

    def _compute_source_fingerprint(self, doc: Dict[str, Any]) -> str:
        file_path = self._resolve_doc_file_path(doc)
        if file_path is not None and file_path.exists():
            try:
                return hashlib.sha1(file_path.read_bytes()).hexdigest()
            except OSError as exc:
                logger.warning("读取原始文件指纹失败，回退到文本指纹: %s", exc)

        text = doc.get("text") or ""
        return hashlib.sha1(text.encode("utf-8")).hexdigest()

    def _ensure_original_viewable(self, doc: Dict[str, Any]) -> Path:
        if doc.get("source_version") != 2 or not doc.get("has_original_file"):
            raise ValueError("该文档需重新上传并重建索引后才能直达原文。")
        file_path = self._resolve_doc_file_path(doc)
        if file_path is None or not file_path.exists():
            raise ValueError("原始文档文件不存在，请重新上传并重建索引。")
        return file_path

    @staticmethod
    def _normalize_highlight_range(text: str, start_pos: int, end_pos: int) -> Dict[str, int]:
        text_length = len(text)
        start = max(0, min(int(start_pos), text_length))
        end = max(start, min(int(end_pos), text_length))
        return {"start": start, "end": end}

    def _refresh_index_cache_if_stale(self, kb_id: str) -> None:
        if not kb_id:
            return

        cached_ids = self.kb_chunk_ids.get(kb_id, [])
        repo_list_chunks = getattr(self.repo, "list_chunks", None)
        if not callable(repo_list_chunks):
            return
        repo_chunks = repo_list_chunks(indexed_only=True, kb_id=kb_id)
        if not repo_chunks:
            return

        repo_chunk_ids = [row["chunk_id"] for row in repo_chunks]
        if cached_ids and len(cached_ids) == len(repo_chunk_ids) and set(cached_ids) == set(repo_chunk_ids):
            return

        logger.info(
            "检测到知识库索引缓存过期，自动刷新: kb_id=%s cached=%d repo=%d",
            kb_id,
            len(cached_ids),
            len(repo_chunk_ids),
        )
        self._reload_index_cache()

    def _get_kb_chunk_ids(self, kb_id: str) -> List[str]:
        self._refresh_index_cache_if_stale(kb_id)
        return list(self.kb_chunk_ids.get(kb_id, []))

    def _build_kb_bm25_index(self, kb_id: str) -> tuple[Optional[BM25Okapi], List[str]]:
        chunk_ids = self._get_kb_chunk_ids(kb_id)
        if not chunk_ids:
            return None, []
        corpus_tokens = [self.chunk_terms.get(chunk_id, []) for chunk_id in chunk_ids]
        return BM25Okapi(corpus_tokens), chunk_ids

    def _build_kb_vector_state(self, kb_id: str) -> tuple[List[str], np.ndarray]:
        chunk_ids = self._get_kb_chunk_ids(kb_id)
        if not chunk_ids or self.vector_matrix.size == 0:
            return [], np.zeros((0, 1), dtype=np.float32)
        indexes = [self.vector_chunk_index[chunk_id] for chunk_id in chunk_ids if chunk_id in self.vector_chunk_index]
        if not indexes:
            return [], np.zeros((0, 1), dtype=np.float32)
        matrix = self.vector_matrix[indexes]
        filtered_chunk_ids = [self.vector_chunk_ids[idx] for idx in indexes]
        return filtered_chunk_ids, matrix

    def _ensure_knowledge_base_exists(self, kb_id: str) -> Dict[str, Any]:
        kb = self.repo.get_knowledge_base(kb_id)
        if kb is None:
            raise KeyError("知识库不存在")
        return kb

    def _ensure_citation_access(self, citation_id: str, user_id: str) -> Dict[str, Any]:
        citation = self.repo.get_citation_access_context(citation_id)
        if citation is None:
            raise KeyError("引用不存在")
        owner = citation.get("session_user_id")
        if owner and owner != user_id:
            raise KeyError("引用不存在")
        return citation

    # ─── ChromaDB 初始化 ──────────────────────────────────
    def _init_chroma(self) -> None:
        backend = (settings.VECTOR_DB_BACKEND or "").strip().lower()
        if backend != "chroma":
            return
        if chromadb is None:
            logger.warning("chromadb 不可用，向量检索将使用内存回退")
            return
        data_root = Path(settings.DATA_DIR)
        persist_dir = Path(settings.CHROMA_PERSIST_DIR)
        if not persist_dir.is_absolute():
            if persist_dir.parts and persist_dir.parts[0] == data_root.name:
                persist_dir = persist_dir
            else:
                persist_dir = data_root / persist_dir
        try:
            persist_dir.mkdir(parents=True, exist_ok=True)
            self.chroma_client = chromadb.PersistentClient(path=str(persist_dir))
            self.chroma_collection = self.chroma_client.get_or_create_collection(
                name=settings.CHROMA_COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )
            logger.info("chroma initialized: %s", persist_dir)
        except Exception as exc:
            logger.warning("初始化 Chroma 失败: %s", exc)
            self.chroma_client = None
            self.chroma_collection = None

    # ─── 索引缓存管理 ────────────────────────────────────
    def _reload_index_cache(self) -> None:
        with self._lock:
            self.chunk_lookup.clear()
            self.chunk_terms.clear()
            self.doc_chunk_ids.clear()
            self.chunk_kb_ids.clear()
            self.kb_chunk_ids.clear()
            repo_list_chunks = getattr(self.repo, "list_chunks", None)
            if not callable(repo_list_chunks):
                return
            for row in repo_list_chunks(indexed_only=True):
                chunk = ChunkRecord(
                    chunk_id=row["chunk_id"],
                    doc_id=row["doc_id"],
                    chunk_index=row["chunk_index"],
                    chunk_text=row["chunk_text"],
                    start_pos=row["start_pos"],
                    end_pos=row["end_pos"],
                    section=row.get("section"),
                    article_no=row.get("article_no"),
                    page_start=row.get("page_start"),
                    page_end=row.get("page_end"),
                    locator_json=row.get("locator_json") or {},
                )
                self.chunk_lookup[chunk.chunk_id] = chunk
                self.chunk_terms[chunk.chunk_id] = tokenize(chunk.chunk_text)
                self.doc_chunk_ids.setdefault(chunk.doc_id, []).append(chunk.chunk_id)
                kb_id = str(row.get("kb_id") or "")
                self.chunk_kb_ids[chunk.chunk_id] = kb_id
                if kb_id:
                    self.kb_chunk_ids.setdefault(kb_id, []).append(chunk.chunk_id)
            self._rebuild_bm25_index()
            self._rebuild_vector_index()

    def _rebuild_bm25_index(self) -> None:
        if not self.bm25_enabled:
            self.bm25_index = None
            self.bm25_chunk_ids = []
            return
        chunk_ids = list(self.chunk_lookup.keys())
        if not chunk_ids:
            self.bm25_index = None
            self.bm25_chunk_ids = []
            return
        corpus_tokens = [self.chunk_terms.get(cid, []) for cid in chunk_ids]
        self.bm25_index = BM25Okapi(corpus_tokens)
        self.bm25_chunk_ids = chunk_ids

    def _clear_chroma(self) -> None:
        if self.chroma_collection is None:
            return
        try:
            existing = self.chroma_collection.get(include=[])
            ids = existing.get("ids", [])
            if ids:
                self.chroma_collection.delete(ids=ids)
        except Exception as exc:
            logger.warning("清空 Chroma 失败: %s", exc)

    def _rebuild_vector_index(self) -> None:
        if not self.vector_enabled:
            self.vector_chunk_ids = []
            self.vector_matrix = np.zeros((0, 1), dtype=np.float32)
            self.vector_chunk_index = {}
            self._clear_chroma()
            return
        chunk_ids = list(self.chunk_lookup.keys())
        if not chunk_ids:
            self.vector_chunk_ids = []
            self.vector_matrix = np.zeros((0, 1), dtype=np.float32)
            self.vector_chunk_index = {}
            self._clear_chroma()
            return
        from .text_utils import l2_normalize_rows
        texts = [self.chunk_lookup[cid].chunk_text for cid in chunk_ids]
        try:
            embeddings = self.embedding_service.embed_texts(texts)
        except Exception as exc:
            logger.warning("rebuild vector index failed, fallback to empty vector index: %s", exc)
            self.vector_chunk_ids = []
            self.vector_matrix = np.zeros((0, 1), dtype=np.float32)
            self.vector_chunk_index = {}
            self._clear_chroma()
            return
        embeddings = np.asarray(embeddings, dtype=np.float32)
        embeddings = l2_normalize_rows(embeddings)
        self.vector_chunk_ids = chunk_ids
        self.vector_matrix = embeddings
        self.vector_chunk_index = {chunk_id: idx for idx, chunk_id in enumerate(chunk_ids)}
        if self.chroma_collection is None:
            return
        try:
            self._clear_chroma()
            metadatas = []
            for cid in chunk_ids:
                chunk = self.chunk_lookup[cid]
                metadatas.append({
                    "doc_id": chunk.doc_id,
                    "chunk_index": chunk.chunk_index,
                    "section": chunk.section or "",
                    "article_no": chunk.article_no or "",
                })
            self.chroma_collection.upsert(
                ids=chunk_ids,
                documents=texts,
                embeddings=embeddings.tolist(),
                metadatas=metadatas,
            )
        except Exception as exc:
            logger.warning("Chroma upsert 失败: %s", exc)

# ─── 懒加载引擎实例（router 仍通过 from app.core.rag_engine import engine 使用）
@lru_cache(maxsize=1)
def get_engine() -> LegalRagService:
    return LegalRagService(default_chunk_size=settings.CHUNK_SIZE, default_chunk_overlap=settings.CHUNK_OVERLAP)


class _LazyEngineProxy:
    def __getattr__(self, name: str):
        return getattr(get_engine(), name)


engine = _LazyEngineProxy()

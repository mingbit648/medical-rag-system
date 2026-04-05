"""文档管理、知识库、引用与文件视图 mixin。"""

from __future__ import annotations

import mimetypes
import shutil
import uuid

from typing import Any, Dict, List, Optional

from app.core.config import settings

from .chunker import CHUNK_STRATEGY_VERSION, chunk_text
from .doc_ingestion import import_document
from .text_utils import now_iso


def _rag_api():
    from app.core import rag_engine as rag_api
    return rag_api


class LegalRagAdminMixin:
    # ─── 文档管理 (委托) ─────────────────────────────────
    def import_document(self, kb_id: str, uploaded_by: str, file_name: str, content: bytes, doc_type=None, source_url=None, overwrite_doc_id=None):
        self._ensure_knowledge_base_exists(kb_id)
        return import_document(
            self.repo,
            kb_id,
            uploaded_by,
            file_name,
            content,
            doc_type,
            source_url,
            overwrite_doc_id=overwrite_doc_id,
        )

    def build_index(self, doc_id, chunk_size=None, overlap=None, bm25_enabled=True, vector_enabled=True, embed_model=None):
        doc = self.repo.get_document(doc_id)
        if doc is None:
            raise KeyError("文档不存在")
        c_size = chunk_size or self.default_chunk_size
        c_overlap = self.default_chunk_overlap if overlap is None else overlap
        document_meta = {**(doc.get("meta_json") or {})}
        document_meta["source_fingerprint"] = document_meta.get("source_fingerprint") or self._compute_source_fingerprint(doc)
        document_meta["title"] = doc.get("title")
        chunk_rows = chunk_text(
            doc["text"],
            c_size,
            c_overlap,
            doc_id,
            doc_type=doc["doc_type"],
            document_meta=document_meta,
        )
        semantic_chunking_enabled = any((row.get("locator_json") or {}).get("unit_kind") == "article" for row in chunk_rows)
        self.repo.replace_chunks_and_update_document(
            doc_id,
            parse_status="indexed",
            chunks=chunk_rows,
            meta_updates={
                "source_fingerprint": document_meta["source_fingerprint"],
                "chunk_strategy_version": CHUNK_STRATEGY_VERSION,
                "semantic_chunking_enabled": semantic_chunking_enabled,
            },
        )
        self.bm25_enabled = bm25_enabled
        self.vector_enabled = vector_enabled
        if embed_model:
            self.embedding_service.set_model(embed_model)
        self._reload_index_cache()
        return {
            "doc_id": doc_id, "status": "indexed", "chunks": len(chunk_rows),
            "chunk": {"size": c_size, "overlap": c_overlap},
            "bm25": {"enabled": self.bm25_enabled},
            "vector": {"enabled": self.vector_enabled, "embed_model": self.embedding_service.name},
        }

    def enqueue_index_job(self, *, doc_id: str, requested_by: str, options: Dict[str, Any]) -> Dict[str, Any]:
        doc = self.repo.get_document(doc_id, include_text=False)
        if doc is None:
            raise KeyError("文档不存在")

        job = self.repo.enqueue_index_job(
            job_id=f"idxjob_{uuid.uuid4().hex[:16]}",
            doc_id=doc_id,
            kb_id=doc["kb_id"],
            requested_by=requested_by,
            payload=options,
            max_attempts=settings.INDEX_JOB_MAX_ATTEMPTS,
            created_at=now_iso(),
        )
        self.repo.update_document_index_status(doc_id, parse_status="indexing")
        return {
            "job_id": job["job_id"],
            "doc_id": doc_id,
            "kb_id": doc["kb_id"],
            "status": "indexing",
            "parse_status": "indexing",
        }

    def process_next_index_job(self) -> Optional[Dict[str, Any]]:
        job = self.repo.claim_next_index_job(now_value=now_iso())
        if job is None:
            return None

        payload = job.get("payload") or {}
        try:
            result = self.build_index(
                job["doc_id"],
                chunk_size=(payload.get("chunk") or {}).get("size"),
                overlap=(payload.get("chunk") or {}).get("overlap"),
                bm25_enabled=(payload.get("bm25") or {}).get("enabled", True),
                vector_enabled=(payload.get("vector") or {}).get("enabled", True),
                embed_model=(payload.get("vector") or {}).get("embed_model"),
            )
            self.repo.complete_index_job(job["job_id"], finished_at=now_iso())
            return {
                "job_id": job["job_id"],
                "doc_id": job["doc_id"],
                "kb_id": job["kb_id"],
                "status": "indexed",
                "result": result,
            }
        except Exception as exc:
            error_message = str(exc)
            self.repo.fail_index_job(job["job_id"], error_message=error_message, finished_at=now_iso())
            self.repo.update_document_index_status(job["doc_id"], parse_status="failed")
            _rag_api().logger.exception("index job failed: %s", job["job_id"])
            return {
                "job_id": job["job_id"],
                "doc_id": job["doc_id"],
                "kb_id": job["kb_id"],
                "status": "failed",
                "error": error_message,
            }

    def get_doc_status(self, doc_id):
        doc = self.repo.get_document(doc_id, include_text=False)
        if doc is None:
            raise KeyError("文档不存在")
        latest_job = self.repo.get_latest_index_job_for_doc(doc_id)
        result = {
            "doc_id": doc["doc_id"],
            "title": doc["title"],
            "doc_type": doc["doc_type"],
            "parse_status": doc["parse_status"],
            "chunks": doc.get("chunks", 0),
            "created_at": doc["created_at"],
            "kb_id": doc.get("kb_id"),
        }
        if latest_job:
            result["latest_job"] = {
                "job_id": latest_job["job_id"],
                "status": latest_job["status"],
                "attempts": latest_job.get("attempts", 0),
                "error_message": latest_job.get("error_message"),
                "updated_at": latest_job.get("updated_at"),
            }
        return result

    def list_docs(self, kb_id: str):
        self._ensure_knowledge_base_exists(kb_id)
        docs = self.repo.list_documents(include_text=False, kb_id=kb_id)
        return [{"doc_id": d["doc_id"], "title": d["title"], "doc_type": d["doc_type"],
                 "parse_status": d["parse_status"], "chunks": d.get("chunks", 0), "created_at": d["created_at"], "kb_id": d.get("kb_id"),
                 "category": d.get("category"), "original_file_name": d.get("original_file_name"),
                 "source_fingerprint": d.get("source_fingerprint"),
                 "chunk_strategy_version": d.get("chunk_strategy_version"),
                 "semantic_chunking_enabled": d.get("semantic_chunking_enabled")} for d in docs]

    def update_document_category(self, doc_id: str, category: Optional[str]) -> Dict[str, Any]:
        doc = self.repo.get_document(doc_id, include_text=False)
        if doc is None:
            raise KeyError("文档不存在")

        normalized_category = None
        if category is not None:
            normalized_category = " ".join(str(category).split()).strip()
            if not normalized_category:
                normalized_category = None
            elif len(normalized_category) > 60:
                raise ValueError("文档类别长度不能超过 60 个字符")

        updated = self.repo.update_document_category(doc_id, normalized_category)
        if updated is None:
            raise KeyError("文档不存在")
        return {
            "doc_id": updated["doc_id"],
            "title": updated["title"],
            "doc_type": updated["doc_type"],
            "parse_status": updated["parse_status"],
            "chunks": updated.get("chunks", 0),
            "created_at": updated["created_at"],
            "kb_id": updated.get("kb_id"),
            "category": updated.get("category"),
        }

    def delete_document(self, doc_id: str) -> bool:
        """删除文档及其关联数据，并重建索引缓存。"""
        doc = self.repo.get_document(doc_id, include_text=False)
        if doc is None:
            raise KeyError("文档不存在")
        file_path = self._resolve_doc_file_path(doc)
        deleted = self.repo.delete_document(doc_id)
        if deleted:
            upload_dir = (self._data_root() / "uploads" / doc_id)
            if upload_dir.exists():
                shutil.rmtree(upload_dir, ignore_errors=True)
            elif file_path and file_path.exists():
                try:
                    file_path.unlink()
                except OSError:
                    _rag_api().logger.warning("删除原始文件失败: %s", file_path)
            self._reload_index_cache()
        return deleted

    def list_knowledge_bases(self, *, user_id: str, user_role: str) -> List[Dict[str, Any]]:
        return [
            {
                "kb_id": kb["kb_id"],
                "name": kb["name"],
                "description": kb.get("description"),
                "status": kb.get("status", "active"),
                "owner_user_id": kb.get("owner_user_id"),
                "visibility": kb.get("visibility", "system"),
                "access_level": kb.get("access_level"),
                "is_default": bool(kb.get("is_default")),
                "created_by": kb.get("created_by"),
                "created_at": kb.get("created_at"),
                "updated_at": kb.get("updated_at"),
                "document_count": int(kb.get("document_count") or 0),
            }
            for kb in self.repo.list_accessible_knowledge_bases(user_id=user_id, role=user_role)
        ]

    def create_knowledge_base(self, *, user_id: str, name: str, description: Optional[str]) -> Dict[str, Any]:
        normalized_name = (name or "").strip()
        if not normalized_name:
            raise ValueError("知识库名称不能为空")
        if self.repo.get_knowledge_base_by_name(normalized_name, owner_user_id=user_id, visibility="private"):
            raise ValueError("知识库名称已存在")
        now = now_iso()
        return self.repo.create_knowledge_base(
            kb_id=f"kb_{uuid.uuid4().hex[:12]}",
            name=normalized_name,
            description=(description or "").strip() or None,
            status="active",
            created_by=user_id,
            owner_user_id=user_id,
            visibility="private",
            is_default=False,
            created_at=now,
            updated_at=now,
        )

    def update_knowledge_base(
        self,
        *,
        user_id: str,
        user_role: str,
        kb_id: str,
        name: Optional[str],
        description: Optional[str],
        status: Optional[str],
    ) -> Dict[str, Any]:
        if status and status not in {"active", "disabled"}:
            raise ValueError("知识库状态仅支持 active / disabled")
        existing = self.repo.get_knowledge_base(kb_id)
        if existing is None:
            raise KeyError("知识库不存在")
        if existing.get("visibility") == "private" and existing.get("owner_user_id") != user_id:
            raise KeyError("知识库不存在")
        if existing.get("visibility") == "system" and user_role != "admin":
            raise PermissionError("当前知识库无写入权限")
        normalized_name = name.strip() if name else None
        if normalized_name and normalized_name != existing.get("name"):
            duplicated = self.repo.get_knowledge_base_by_name(
                normalized_name,
                owner_user_id=existing.get("owner_user_id"),
                visibility=existing.get("visibility"),
            )
            if duplicated and duplicated.get("kb_id") != kb_id:
                raise ValueError("知识库名称已存在")
        updated = self.repo.update_knowledge_base(
            kb_id,
            name=normalized_name if normalized_name else None,
            description=(description or "").strip() if description is not None else None,
            status=status,
            updated_at=now_iso(),
        )
        if updated is None:
            raise KeyError("知识库不存在")
        return updated

    def delete_knowledge_base(self, *, user_id: str, kb_id: str) -> Dict[str, Any]:
        existing = self.repo.get_knowledge_base(kb_id)
        if existing is None:
            raise KeyError("知识库不存在")
        if existing.get("visibility") != "private":
            raise PermissionError("系统知识库不允许删除")
        if existing.get("owner_user_id") != user_id:
            raise KeyError("知识库不存在")
        if self.repo.count_knowledge_base_documents(kb_id) > 0:
            raise ValueError("仅允许删除空私有知识库")
        if self.repo.count_private_knowledge_bases(user_id) <= 1:
            raise ValueError("至少保留一个私有知识库")

        deleted = self.repo.delete_knowledge_base(kb_id)
        if not deleted:
            raise KeyError("知识库不存在")

        if existing.get("is_default"):
            remaining = self.repo.list_private_knowledge_bases(user_id)
            if remaining:
                self.repo.update_knowledge_base(remaining[0]["kb_id"], is_default=True, updated_at=now_iso())

        return {"kb_id": kb_id, "deleted": True}


    # ─── 文档视图与引用 ─────────────────────────────────
    def get_citation_view(self, user_id, citation_id, context_before, context_after):
        citation = self._ensure_citation_access(citation_id, user_id)
        payload = citation["payload"]
        chunk = self.chunk_lookup.get(citation["chunk_id"])
        doc = self.repo.get_document(citation["doc_id"])
        if chunk is None or doc is None:
            return {
                "doc_id": citation["doc_id"], "doc_type": "unknown",
                "context_text": payload.get("snippet", ""),
                "highlight": {"method": "whole_chunk", "chunk_text": payload.get("snippet", ""), "reason": "chunk_not_found"},
                "fallback": {"reason": "chunk_or_doc_missing"},
            }
        full_text = doc.get("text", "")
        start = max(0, chunk.start_pos - context_before)
        end = min(len(full_text), chunk.end_pos + context_after)
        context_text = full_text[start:end]
        local_start = max(0, chunk.start_pos - start)
        local_end = max(local_start, min(len(context_text), chunk.end_pos - start))
        return {
            "doc_id": doc["doc_id"], "doc_type": doc["doc_type"],
            "context_text": context_text,
            "highlight": {"method": "offset", "start": local_start, "end": local_end},
            "fallback": None,
        }

    def get_document_file(self, doc_id: str) -> Dict[str, Any]:
        doc = self.repo.get_document(doc_id, include_text=False)
        if doc is None:
            raise KeyError("文档不存在")
        file_path = self._ensure_original_viewable(doc)
        media_type = doc.get("mime_type") or mimetypes.guess_type(doc.get("original_file_name") or file_path.name)[0] or "application/octet-stream"
        return {
            "doc": doc,
            "file_path": file_path,
            "media_type": media_type,
            "file_name": doc.get("original_file_name") or file_path.name,
        }

    def get_citation_open_target(self, user_id: str, citation_id: str) -> Dict[str, Any]:
        citation = self._ensure_citation_access(citation_id, user_id)

        doc = self.repo.get_document(citation["doc_id"], include_text=False)
        chunk = self.chunk_lookup.get(citation["chunk_id"])
        if doc is None or chunk is None:
            raise KeyError("引用对应文档或片段不存在")

        self._ensure_original_viewable(doc)

        doc_id = doc["doc_id"]
        download_url = f"{settings.API_PREFIX}/docs/{doc_id}/file"
        if doc["doc_type"] == "pdf":
            page = chunk.page_start or citation["payload"].get("location", {}).get("page")
            page_part = int(page) if page else None
            url = download_url if page_part is None else f"{download_url}#page={page_part}"
            segment_label = f"第 {page_part} 页" if page_part else "原始 PDF"
            return {
                "doc_id": doc_id,
                "title": doc["title"],
                "doc_type": doc["doc_type"],
                "target_kind": "pdf",
                "url": url,
                "page": page_part,
                "segment_label": segment_label,
                "download_url": download_url,
                "viewer_ready": True,
            }

        locator = chunk.locator_json or {}
        paragraph_start = locator.get("paragraph_start")
        paragraph_end = locator.get("paragraph_end")
        if paragraph_start and paragraph_end:
            if paragraph_start == paragraph_end:
                segment_label = f"第 {paragraph_start} 段"
            else:
                segment_label = f"第 {paragraph_start}-{paragraph_end} 段"
        else:
            segment_label = citation["payload"].get("location", {}).get("section") or "定位片段"

        return {
            "doc_id": doc_id,
            "title": doc["title"],
            "doc_type": doc["doc_type"],
            "target_kind": "text_viewer",
            "url": f"/document-viewer/?doc_id={doc_id}&citation_id={citation_id}",
            "page": None,
            "segment_label": segment_label,
            "download_url": download_url,
            "viewer_ready": True,
        }

    def get_document_viewer_content(self, user_id: str, doc_id: str, citation_id: str) -> Dict[str, Any]:
        doc = self.repo.get_document(doc_id)
        if doc is None:
            raise KeyError("文档不存在")

        citation = self._ensure_citation_access(citation_id, user_id)
        if citation["doc_id"] != doc_id:
            raise KeyError("引用不存在")

        chunk = self.chunk_lookup.get(citation["chunk_id"])
        if chunk is None:
            raise KeyError("引用片段不存在")

        self._ensure_original_viewable(doc)

        full_text = doc.get("text", "")
        highlight = self._normalize_highlight_range(full_text, chunk.start_pos, chunk.end_pos)

        return {
            "doc_id": doc_id,
            "title": doc["title"],
            "doc_type": doc["doc_type"],
            "viewer_mode": doc.get("viewer_mode") or "structured_text",
            "download_url": f"{settings.API_PREFIX}/docs/{doc_id}/file",
            "text": full_text,
            "highlight": highlight,
            "citation_meta": {
                "section": chunk.section,
                "article_no": chunk.article_no,
                "snippet": citation["payload"].get("snippet", ""),
            },
        }

    def get_document_detail(self, doc_id: str) -> Dict[str, Any]:
        doc = self.repo.get_document(doc_id)
        if doc is None:
            raise KeyError("文档不存在")

        chunk_items = self.repo.list_chunks(doc_id=doc_id)
        return {
            "doc_id": doc["doc_id"],
            "kb_id": doc.get("kb_id"),
            "title": doc["title"],
            "doc_type": doc["doc_type"],
            "parse_status": doc["parse_status"],
            "chunks": doc.get("chunks", 0),
            "created_at": doc["created_at"],
            "category": doc.get("category"),
            "original_file_name": doc.get("original_file_name"),
            "viewer_mode": doc.get("viewer_mode") or "structured_text",
            "download_url": f"{settings.API_PREFIX}/docs/{doc_id}/file" if doc.get("has_original_file") else None,
            "text": doc.get("text", ""),
            "chunk_items": [
                {
                    "chunk_id": chunk["chunk_id"],
                    "chunk_index": chunk["chunk_index"],
                    "chunk_text": chunk["chunk_text"],
                    "start_pos": chunk["start_pos"],
                    "end_pos": chunk["end_pos"],
                    "section": chunk.get("section"),
                    "article_no": chunk.get("article_no"),
                    "page_start": chunk.get("page_start"),
                    "page_end": chunk.get("page_end"),
                    "locator_json": chunk.get("locator_json") or {},
                }
                for chunk in chunk_items
            ],
        }


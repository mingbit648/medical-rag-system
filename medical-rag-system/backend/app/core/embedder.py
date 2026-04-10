"""Embedding 服务：支持 SiliconFlow API、SentenceTransformer 和 Hash fallback。"""

import hashlib
import logging
import threading
from typing import Any, List, Optional, Sequence

import httpx
import numpy as np

from .text_utils import l2_normalize_rows, tokenize

logger = logging.getLogger(__name__)

SILICONFLOW_TEXT_LIMIT = 384

try:
    from sentence_transformers import SentenceTransformer
except Exception:  # pragma: no cover
    SentenceTransformer = None


class EmbeddingProvider:
    def embed_texts(self, texts: Sequence[str]) -> np.ndarray:
        raise NotImplementedError

    @property
    def name(self) -> str:
        raise NotImplementedError

    @property
    def provider_type(self) -> str:
        raise NotImplementedError

    @property
    def model_id(self) -> str:
        return self.name


def _stable_hash_slot(token: str, dim: int) -> int:
    digest = hashlib.sha1(token.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big", signed=False) % dim


def _prepare_siliconflow_text(text: str) -> str:
    normalized = " ".join((text or "").split())
    if len(normalized) <= SILICONFLOW_TEXT_LIMIT:
        return normalized
    return normalized[:SILICONFLOW_TEXT_LIMIT]


class HashEmbeddingProvider(EmbeddingProvider):
    def __init__(self, dim: int = 256):
        self.dim = dim

    @property
    def name(self) -> str:
        return f"hash-{self.dim}"

    @property
    def provider_type(self) -> str:
        return "hash"

    def embed_texts(self, texts: Sequence[str]) -> np.ndarray:
        rows: List[np.ndarray] = []
        for text in texts:
            vec = np.zeros(self.dim, dtype=np.float32)
            for token in tokenize(text):
                slot = _stable_hash_slot(token, self.dim)
                vec[slot] += 1.0
            rows.append(vec)
        matrix = np.stack(rows) if rows else np.zeros((0, self.dim), dtype=np.float32)
        return l2_normalize_rows(matrix)


class SiliconFlowEmbeddingProvider(EmbeddingProvider):
    """通过 SiliconFlow API 获取文本向量。"""

    BATCH_SIZE = 16

    def __init__(self, api_key: str, base_url: str, model: str):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self._client = httpx.Client(timeout=60.0)

    @property
    def name(self) -> str:
        return f"siliconflow/{self.model}"

    @property
    def provider_type(self) -> str:
        return "siliconflow"

    @property
    def model_id(self) -> str:
        return self.model

    def _request_embeddings(self, batch: Sequence[str]) -> list[list[float]]:
        resp = self._client.post(
            f"{self.base_url}/embeddings",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "input": [_prepare_siliconflow_text(text) for text in batch],
                "encoding_format": "float",
            },
        )
        resp.raise_for_status()
        data = resp.json()
        items = sorted(data["data"], key=lambda x: x["index"])
        return [item["embedding"] for item in items]

    def _embed_batch_with_retry(self, batch: Sequence[str]) -> list[list[float]]:
        try:
            return self._request_embeddings(batch)
        except httpx.HTTPStatusError as exc:
            if exc.response is None or exc.response.status_code != 413 or len(batch) <= 1:
                raise
            midpoint = max(1, len(batch) // 2)
            logger.warning(
                "SiliconFlow embedding 批次过大，自动拆分重试: size=%d -> %d + %d",
                len(batch),
                midpoint,
                len(batch) - midpoint,
            )
            return self._embed_batch_with_retry(batch[:midpoint]) + self._embed_batch_with_retry(batch[midpoint:])

    def embed_texts(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, 1), dtype=np.float32)
        all_embeddings: List[List[float]] = []
        text_list = list(texts)
        for start in range(0, len(text_list), self.BATCH_SIZE):
            batch = text_list[start : start + self.BATCH_SIZE]
            all_embeddings.extend(self._embed_batch_with_retry(batch))
        if len(all_embeddings) != len(text_list):
            logger.error(
                "SiliconFlow embeddings count mismatch: expected %d, got %d",
                len(text_list),
                len(all_embeddings),
            )
            raise RuntimeError("SiliconFlow embeddings count mismatch")
        matrix = np.array(all_embeddings, dtype=np.float32)
        return l2_normalize_rows(matrix)


class SentenceTransformerEmbeddingProvider(EmbeddingProvider):
    def __init__(self, model_name: str):
        self.model_name = model_name
        self._model: Optional[Any] = None
        self._lock = threading.Lock()

    @property
    def name(self) -> str:
        return self.model_name

    @property
    def provider_type(self) -> str:
        return "sentence-transformers"

    @property
    def model_id(self) -> str:
        return self.model_name

    def _load_model(self) -> Any:
        if self._model is not None:
            return self._model
        with self._lock:
            if self._model is not None:
                return self._model
            if SentenceTransformer is None:
                raise RuntimeError("sentence-transformers 不可用")
            self._model = SentenceTransformer(self.model_name)
            return self._model

    def embed_texts(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, 1), dtype=np.float32)
        model = self._load_model()
        emb = model.encode(
            list(texts),
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        emb = np.asarray(emb, dtype=np.float32)
        return emb if emb.ndim == 2 else np.expand_dims(emb, axis=0)


class EmbeddingService:
    def __init__(self, model_name: str):
        self._lock = threading.Lock()
        self._configured_provider = "auto"
        self._requested_model_name = (model_name or "").strip()
        self._fallback_active = False
        self._fallback_reason: Optional[str] = None
        self._provider: EmbeddingProvider = self._build_provider(model_name)

    def _fallback_to_hash(self, reason: Exception) -> EmbeddingProvider:
        with self._lock:
            if isinstance(self._provider, HashEmbeddingProvider):
                self._fallback_active = True
                self._fallback_reason = str(reason)
                return self._provider
            logger.warning("embedding provider 失败，自动降级为 hash embedding: %s", reason)
            self._provider = HashEmbeddingProvider()
            self._fallback_active = True
            self._fallback_reason = str(reason)
            return self._provider

    def _build_provider(self, model_name: str) -> EmbeddingProvider:
        from app.core.config import settings

        provider_type = (settings.EMBEDDING_PROVIDER or "").strip().lower()
        wanted = (model_name or "").strip()
        self._configured_provider = provider_type or "auto"
        self._requested_model_name = wanted
        self._fallback_active = False
        self._fallback_reason = None

        if provider_type in {"hash", "mock", "simple-local", "local-hash"}:
            return HashEmbeddingProvider()

        # SiliconFlow 在线 API
        if provider_type == "siliconflow":
            api_key = settings.SILICONFLOW_API_KEY
            if not api_key:
                logger.warning("SILICONFLOW_API_KEY 未设置，降级为 hash embedding")
                self._fallback_active = True
                self._fallback_reason = "SILICONFLOW_API_KEY 未设置"
                return HashEmbeddingProvider()
            logger.info("使用 SiliconFlow embedding: %s", settings.SILICONFLOW_EMBED_MODEL)
            return SiliconFlowEmbeddingProvider(
                api_key=api_key,
                base_url=settings.SILICONFLOW_BASE_URL,
                model=settings.SILICONFLOW_EMBED_MODEL,
            )

        if provider_type not in {"", "auto", "sentence-transformers", "local", "transformers"}:
            logger.warning("未知 EMBEDDING_PROVIDER=%s，降级为 hash embedding", settings.EMBEDDING_PROVIDER)
            self._fallback_active = True
            self._fallback_reason = f"未知 EMBEDDING_PROVIDER={settings.EMBEDDING_PROVIDER}"
            return HashEmbeddingProvider()

        # 本地 hash / mock
        if wanted.lower() in {"", "simple-local", "hash", "mock"}:
            return HashEmbeddingProvider()

        # SentenceTransformer 本地模型
        try:
            return SentenceTransformerEmbeddingProvider(wanted)
        except Exception as exc:  # pragma: no cover
            logger.warning("加载 embedding 模型失败，降级为 hash embedding: %s", exc)
            self._fallback_active = True
            self._fallback_reason = str(exc)
            return HashEmbeddingProvider()

    @property
    def name(self) -> str:
        return self._provider.name

    def set_model(self, model_name: str) -> bool:
        model_name = (model_name or "").strip()
        if not model_name:
            return False
        with self._lock:
            if model_name == self._provider.name:
                return False
            self._provider = self._build_provider(model_name)
            return True

    def embed_texts(self, texts: Sequence[str]) -> np.ndarray:
        try:
            return self._provider.embed_texts(texts)
        except Exception as exc:
            provider = self._fallback_to_hash(exc)
            return provider.embed_texts(texts)

    def describe_runtime(self) -> dict[str, Any]:
        return {
            "configured_provider": self._configured_provider,
            "configured_model": self._requested_model_name,
            "effective_provider": self._provider.provider_type,
            "effective_model": self._provider.model_id,
            "service_name": self._provider.name,
            "fallback_active": self._fallback_active,
            "fallback_reason": self._fallback_reason,
        }

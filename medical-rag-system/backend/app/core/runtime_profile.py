from __future__ import annotations

from typing import Any

from app.core.config import settings


_DEMO_EMBEDDING_PROVIDERS = {"hash"}
_DEMO_RERANK_PROVIDERS = {"heuristic", "simple", "none", "disabled"}


def get_runtime_profile_name() -> str:
    embedding_provider = (settings.EMBEDDING_PROVIDER or "").strip().lower()
    rerank_provider = (settings.RERANK_PROVIDER or "").strip().lower()
    if embedding_provider in _DEMO_EMBEDDING_PROVIDERS and rerank_provider in _DEMO_RERANK_PROVIDERS:
        return "demo"
    return "ml"


def get_runtime_profile_label() -> str:
    return "演示优先" if get_runtime_profile_name() == "demo" else "ML 增强"


def describe_runtime_profile() -> dict[str, Any]:
    embedding_provider = (settings.EMBEDDING_PROVIDER or "").strip().lower() or "hash"
    rerank_provider = (settings.RERANK_PROVIDER or "").strip().lower() or "cross-encoder"
    llm_provider = (settings.LLM_PROVIDER or "").strip().lower() or "deepseek"
    orchestration_backend = (settings.ORCHESTRATION_BACKEND or "").strip().lower() or "langchain"
    if embedding_provider == "siliconflow":
        embedding_model = settings.SILICONFLOW_EMBED_MODEL
    elif embedding_provider == "hash":
        embedding_model = "hash-256"
    else:
        embedding_model = settings.EMBED_MODEL_NAME

    if rerank_provider == "siliconflow":
        rerank_model = settings.SILICONFLOW_RERANK_MODEL
    elif rerank_provider in _DEMO_RERANK_PROVIDERS:
        rerank_model = "heuristic"
    else:
        rerank_model = settings.RERANK_MODEL_NAME

    return {
        "name": get_runtime_profile_name(),
        "label": get_runtime_profile_label(),
        "configured_embedding_provider": embedding_provider,
        "configured_embedding_model": embedding_model,
        "configured_rerank_provider": rerank_provider,
        "configured_rerank_model": rerank_model,
        "configured_llm_provider": llm_provider,
        "configured_llm_model": settings.DEFAULT_LLM_MODEL,
        "configured_orchestration_backend": orchestration_backend,
    }

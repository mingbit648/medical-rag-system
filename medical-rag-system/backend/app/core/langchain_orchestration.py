"""LangChain-based orchestration for the chat RAG path."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from pydantic import ConfigDict, PrivateAttr

from app.core.chat_intent import resolve_response_mode
from app.core.generator import generate_answer, inspect_citation_coverage, make_citation
from app.core.labor_workflow import build_labor_workflow_payload

try:
    from langchain_core.documents import Document
    from langchain_core.retrievers import BaseRetriever
    from langchain_core.runnables import RunnableLambda

    LANGCHAIN_AVAILABLE = True
    LANGCHAIN_IMPORT_ERROR: Exception | None = None
except Exception as exc:  # pragma: no cover - exercised only when dependency is absent.
    Document = Any  # type: ignore[assignment]
    BaseRetriever = object  # type: ignore[assignment]
    RunnableLambda = None
    LANGCHAIN_AVAILABLE = False
    LANGCHAIN_IMPORT_ERROR = exc


@dataclass(slots=True)
class LangChainRagInput:
    query: str
    kb_id: str
    bm25_topn: int = 50
    vector_topn: int = 50
    fusion_k: int = 60
    rerank_topk: int = 30
    rerank_topm: int = 8
    save_citations: bool = True
    llm: Optional[Dict[str, Any]] = None
    history_messages: Optional[List[Dict[str, Any]]] = None
    summary_text: str = ""
    user_query_for_answer: Optional[str] = None
    generate_answer_flag: bool = True
    assistant_message_id: Optional[str] = None
    intent: str = "legal_query"
    case_profile_summary: str = ""
    follow_up_fields: Optional[List[str]] = None
    case_profile: Optional[Dict[str, Any]] = None
    workflow_stage: str = "intake"


@dataclass(slots=True)
class LangChainRagResult:
    answer_md: str
    citations: List[Dict[str, Any]]
    intent: str
    response_mode: str
    evidence_count: int
    workflow: Dict[str, Any]
    debug: Dict[str, Any]

    def to_response(self) -> Dict[str, Any]:
        return {
            "answer_md": self.answer_md,
            "citations": self.citations,
            "intent": self.intent,
            "response_mode": self.response_mode,
            "evidence_count": self.evidence_count,
            "workflow": self.workflow,
            "debug": self.debug,
        }


def _require_langchain() -> None:
    if LANGCHAIN_AVAILABLE:
        return
    detail = str(LANGCHAIN_IMPORT_ERROR) if LANGCHAIN_IMPORT_ERROR is not None else "未知导入错误"
    raise RuntimeError(f"LangChain 依赖不可用，请先安装 backend/requirements.txt 中新增的 langchain 依赖。原始错误: {detail}")


def _build_runtime_debug(engine, *, rerank_runtime: Optional[Dict[str, Any]], retrieval_ms: float, generation_ms: float | None, total_ms: float, reranked: List[Dict[str, Any]], evidence: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {
        "embedding": engine._describe_embedding_runtime(),
        "rerank": rerank_runtime,
        "orchestration_backend": "langchain",
        "timings_ms": {
            "retrieval_total": retrieval_ms,
            "generation": generation_ms,
            "total": total_ms,
        },
        "empty_recall": not bool(reranked),
        "empty_evidence": not bool(evidence),
    }


if LANGCHAIN_AVAILABLE:
    class HybridRagRetriever(BaseRetriever):
        """Expose the existing hybrid retrieval logic through LangChain's retriever interface."""

        kb_id: str
        bm25_topn: int = 50
        vector_topn: int = 50
        fusion_k: int = 60
        rerank_topk: int = 30
        rerank_topm: int = 8
        workflow_stage: str = "intake"

        model_config = ConfigDict(arbitrary_types_allowed=True)

        _engine: Any = PrivateAttr()
        _last_result: Optional[Dict[str, Any]] = PrivateAttr(default=None)

        def __init__(self, *, engine, **kwargs):
            super().__init__(**kwargs)
            self._engine = engine

        @classmethod
        def from_payload(cls, engine, payload: LangChainRagInput) -> "HybridRagRetriever":
            return cls(
                engine=engine,
                kb_id=payload.kb_id,
                bm25_topn=payload.bm25_topn,
                vector_topn=payload.vector_topn,
                fusion_k=payload.fusion_k,
                rerank_topk=payload.rerank_topk,
                rerank_topm=payload.rerank_topm,
                workflow_stage=payload.workflow_stage,
            )

        def _run_retrieval(self, query: str) -> Dict[str, Any]:
            from app.core import rag_engine as rag_api
            from app.core.text_utils import tokenize

            query_tokens = tokenize(query)
            if not query_tokens:
                raise ValueError("查询内容为空或不可解析。")

            chunk_ids = self._engine._get_kb_chunk_ids(self.kb_id)
            retrieval_started_at = time.perf_counter()
            if chunk_ids:
                kb_bm25_index, kb_bm25_chunk_ids = self._engine._build_kb_bm25_index(self.kb_id)
                kb_vector_chunk_ids, kb_vector_matrix = self._engine._build_kb_vector_state(self.kb_id)
                bm25_ranked = rag_api.rank_bm25(
                    query_tokens,
                    self.bm25_topn,
                    self._engine.bm25_enabled,
                    kb_bm25_index,
                    kb_bm25_chunk_ids,
                )
                vector_ranked = rag_api.rank_dense(
                    query,
                    self.vector_topn,
                    self._engine.vector_enabled,
                    self._engine.embedding_service,
                    kb_vector_chunk_ids,
                    kb_vector_matrix,
                    None,
                )
                fused = rag_api.rrf_fusion(bm25_ranked, vector_ranked, self.fusion_k)[: max(1, self.rerank_topk)]
                rerank_runtime: Dict[str, Any] = {}
                reranked = rag_api.rerank(
                    query,
                    query_tokens,
                    fused,
                    bm25_ranked,
                    vector_ranked,
                    self._engine.chunk_lookup,
                    self._engine.chunk_terms,
                    self._engine._cross_encoder_state,
                    self._engine.cross_encoder_model_name,
                    rerank_runtime,
                )
                reranked = self._engine._apply_workflow_category_weights(reranked, self.workflow_stage)
            else:
                bm25_ranked = []
                vector_ranked = []
                fused = []
                reranked = []
                rerank_runtime = None

            retrieval_ms = round((time.perf_counter() - retrieval_started_at) * 1000, 2)
            evidence = [hit for hit in reranked[: max(1, self.rerank_topm)] if hit.get("rerank", 0.0) > 0.05]

            documents: List[Document] = []
            doc_cache: Dict[str, Dict[str, Any] | None] = {}
            for hit in evidence:
                doc_id = hit["doc_id"]
                if doc_id not in doc_cache:
                    doc_cache[doc_id] = self._engine.repo.get_document(doc_id, include_text=False)
                doc = doc_cache[doc_id] or {}
                documents.append(
                    Document(
                        page_content=hit["chunk_text"],
                        metadata={
                            "chunk_id": hit["chunk_id"],
                            "doc_id": doc_id,
                            "section": hit.get("section"),
                            "article_no": hit.get("article_no"),
                            "page_start": hit.get("page_start"),
                            "page_end": hit.get("page_end"),
                            "bm25": float(hit.get("bm25", 0.0)),
                            "vector": float(hit.get("vector", 0.0)),
                            "rrf": float(hit.get("rrf", 0.0)),
                            "rerank": float(hit.get("rerank", 0.0)),
                            "category_weight": float(hit.get("category_weight", 1.0)),
                            "source_title": doc.get("title") or "未知来源",
                        },
                    )
                )

            return {
                "query": query,
                "documents": documents,
                "bm25": bm25_ranked,
                "vector": vector_ranked,
                "fusion": fused,
                "rerank": reranked,
                "evidence": evidence,
                "rerank_runtime": rerank_runtime,
                "retrieval_ms": retrieval_ms,
            }

        def _get_relevant_documents(self, query: str, *, run_manager=None) -> List[Document]:
            self._last_result = self._run_retrieval(query)
            return list(self._last_result["documents"])

        async def _aget_relevant_documents(self, query: str, *, run_manager=None) -> List[Document]:
            return self._get_relevant_documents(query, run_manager=run_manager)

        def consume_last_result(self) -> Dict[str, Any] | None:
            return self._last_result
else:
    class HybridRagRetriever:  # pragma: no cover - only used when dependency is absent.
        def __init__(self, *args, **kwargs):
            _require_langchain()


def _attach_retriever(engine, state: Dict[str, Any]) -> Dict[str, Any]:
    _require_langchain()
    return {
        **state,
        "retriever": HybridRagRetriever.from_payload(engine, state["payload"]),
    }


def _run_retrieval_stage(state: Dict[str, Any]) -> Dict[str, Any]:
    retriever = state["retriever"]
    payload: LangChainRagInput = state["payload"]
    documents = retriever.invoke(payload.query)
    retrieval = retriever.consume_last_result()
    if retrieval is None:
        retrieval = retriever._run_retrieval(payload.query)  # noqa: SLF001
    return {
        **state,
        "documents": documents,
        "retrieval": retrieval,
    }


def _prepare_generation_stage(engine, state: Dict[str, Any]) -> Dict[str, Any]:
    payload: LangChainRagInput = state["payload"]
    retrieval = state["retrieval"]
    evidence = retrieval["evidence"]
    citations = [
        make_citation(engine.repo, hit, persist=payload.save_citations, message_id=payload.assistant_message_id)
        for hit in evidence
    ] if payload.save_citations else []
    evidence_count = len(citations if payload.save_citations else evidence)
    response_mode = resolve_response_mode(payload.intent, evidence_count)
    workflow_payload = build_labor_workflow_payload(
        query=payload.user_query_for_answer or payload.query,
        case_profile=payload.case_profile,
        intent=payload.intent,
        response_mode=response_mode,
        evidence_count=evidence_count,
    )
    return {
        **state,
        "citations": citations,
        "citation_payload": citations if payload.save_citations else evidence,
        "evidence_count": evidence_count,
        "response_mode": response_mode,
        "workflow": workflow_payload,
    }


def _build_context_chain(engine):
    _require_langchain()
    return (
        RunnableLambda(lambda payload: {"payload": payload, "total_started_at": time.perf_counter()})
        | RunnableLambda(lambda state: _attach_retriever(engine, state))
        | RunnableLambda(_run_retrieval_stage)
        | RunnableLambda(lambda state: _prepare_generation_stage(engine, state))
    )


def invoke_langchain_context(engine, payload: LangChainRagInput) -> Dict[str, Any]:
    _require_langchain()
    chain = _build_context_chain(engine)
    return chain.invoke(payload)


def run_langchain_rag(engine, payload: LangChainRagInput) -> LangChainRagResult:
    _require_langchain()
    context = invoke_langchain_context(engine, payload)

    generation_started_at = time.perf_counter()
    answer = ""
    if payload.generate_answer_flag:
        answer = generate_answer(
            query=payload.user_query_for_answer or payload.query,
            citation_like=context["citation_payload"],
            llm=payload.llm or {},
            history_messages=payload.history_messages or [],
            summary_text=payload.summary_text,
            intent=payload.intent,
            response_mode=context["response_mode"],
            case_profile_summary=payload.case_profile_summary,
            follow_up_fields=context["workflow"].get("follow_up_fields") or payload.follow_up_fields or [],
            workflow_payload=context["workflow"],
        )
    generation_ms = round((time.perf_counter() - generation_started_at) * 1000, 2)
    total_ms = round((time.perf_counter() - context["total_started_at"]) * 1000, 2)
    citation_coverage = inspect_citation_coverage(answer, context["citation_payload"]) if answer else None

    return LangChainRagResult(
        answer_md=answer,
        citations=context["citations"],
        intent=payload.intent,
        response_mode=context["response_mode"],
        evidence_count=context["evidence_count"],
        workflow=context["workflow"],
        debug={
            "bm25": context["retrieval"]["bm25"],
            "vector": context["retrieval"]["vector"],
            "fusion": context["retrieval"]["fusion"],
            "rerank": context["retrieval"]["rerank"],
            "runtime": _build_runtime_debug(
                engine,
                rerank_runtime=context["retrieval"]["rerank_runtime"],
                retrieval_ms=context["retrieval"]["retrieval_ms"],
                generation_ms=generation_ms,
                total_ms=total_ms,
                reranked=context["retrieval"]["rerank"],
                evidence=context["retrieval"]["evidence"],
            ),
            "citation_coverage": citation_coverage,
        },
    )


def prepare_langchain_stream(engine, payload: LangChainRagInput) -> Dict[str, Any]:
    _require_langchain()
    context = invoke_langchain_context(engine, payload)
    total_ms = round((time.perf_counter() - context["total_started_at"]) * 1000, 2)
    return {
        **context,
        "debug": {
            "bm25": context["retrieval"]["bm25"],
            "vector": context["retrieval"]["vector"],
            "fusion": context["retrieval"]["fusion"],
            "rerank": context["retrieval"]["rerank"],
            "runtime": _build_runtime_debug(
                engine,
                rerank_runtime=context["retrieval"]["rerank_runtime"],
                retrieval_ms=context["retrieval"]["retrieval_ms"],
                generation_ms=None,
                total_ms=total_ms,
                reranked=context["retrieval"]["rerank"],
                evidence=context["retrieval"]["evidence"],
            ),
            "citation_coverage": None,
        },
    }

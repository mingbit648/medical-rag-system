"""检索与生成 mixin。"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from app.core.chat_intent import resolve_response_mode
from app.core.config import settings
from app.core.generator import generate_answer, generate_answer_stream, inspect_citation_coverage, make_citation
from app.core.labor_workflow import build_labor_workflow_payload, get_workflow_category_weight

from .text_utils import tokenize


def _rag_api():
    from app.core import rag_engine as rag_api
    return rag_api


class LegalRagRetrieveMixin:
    def _describe_embedding_runtime(self) -> Dict[str, Any] | None:
        embedding_service = getattr(self, "embedding_service", None)
        if embedding_service is None or not hasattr(embedding_service, "describe_runtime"):
            return None
        return embedding_service.describe_runtime()

    def _apply_workflow_category_weights(self, hits: List[Dict[str, Any]], workflow_stage: str) -> List[Dict[str, Any]]:
        if not hits:
            return hits

        doc_categories: Dict[str, Optional[str]] = {}
        weighted_hits: List[Dict[str, Any]] = []
        for hit in hits:
            doc_id = hit.get("doc_id")
            if not doc_id:
                weighted_hits.append(hit)
                continue
            if doc_id not in doc_categories:
                doc = self.repo.get_document(doc_id, include_text=False)
                doc_categories[doc_id] = doc.get("category") if doc else None
            weight = get_workflow_category_weight(workflow_stage, doc_categories[doc_id])
            weighted = dict(hit)
            weighted["category"] = doc_categories[doc_id]
            weighted["category_weight"] = weight
            weighted["rerank"] = float(weighted.get("rerank", 0.0)) * weight
            weighted_hits.append(weighted)

        weighted_hits.sort(key=lambda item: item.get("rerank", 0.0), reverse=True)
        return weighted_hits

    # ─── 检索 + 生成 ────────────────────────────────────
    def retrieve(self, query, kb_id, bm25_topn=50, vector_topn=50, fusion_k=60,
                 rerank_topk=30, rerank_topm=8, save_citations=True,
                 llm=None, history_messages=None, summary_text="",
                 user_query_for_answer=None, generate_answer_flag=True,
                 assistant_message_id=None, intent="legal_query",
                 case_profile_summary="", follow_up_fields=None,
                 case_profile=None, workflow_stage="intake"):
        total_started_at = time.perf_counter()
        if intent != "legal_query":
            response_mode = resolve_response_mode(intent, 0)
            workflow_payload = build_labor_workflow_payload(
                query=user_query_for_answer or query,
                case_profile=case_profile,
                intent=intent,
                response_mode=response_mode,
                evidence_count=0,
            )
            answer = ""
            generation_started_at = time.perf_counter()
            if generate_answer_flag:
                answer = generate_answer(
                    query=user_query_for_answer or query,
                    citation_like=[],
                    llm=llm or {},
                    history_messages=history_messages or [],
                    summary_text=summary_text,
                    intent=intent,
                    response_mode=response_mode,
                    case_profile_summary=case_profile_summary,
                    follow_up_fields=workflow_payload.get("follow_up_fields") or follow_up_fields or [],
                    workflow_payload=workflow_payload,
                )
            generation_ms = round((time.perf_counter() - generation_started_at) * 1000, 2)
            total_ms = round((time.perf_counter() - total_started_at) * 1000, 2)
            return {
                "answer_md": answer,
                "citations": [],
                "intent": intent,
                "response_mode": response_mode,
                "evidence_count": 0,
                "workflow": workflow_payload,
                "debug": {
                    "bm25": [],
                    "vector": [],
                    "fusion": [],
                    "rerank": [],
                    "runtime": {
                        "embedding": self._describe_embedding_runtime(),
                        "rerank": None,
                        "timings_ms": {
                            "retrieval_total": 0.0,
                            "generation": generation_ms,
                            "total": total_ms,
                        },
                        "empty_recall": True,
                        "empty_evidence": True,
                    },
                },
            }

        chunk_ids = self._get_kb_chunk_ids(kb_id)
        query_tokens = tokenize(query)
        if not query_tokens:
            raise ValueError("查询内容为空或不可解析。")

        retrieval_started_at = time.perf_counter()
        if chunk_ids:
            kb_bm25_index, kb_bm25_chunk_ids = self._build_kb_bm25_index(kb_id)
            kb_vector_chunk_ids, kb_vector_matrix = self._build_kb_vector_state(kb_id)
            bm25_ranked = _rag_api().rank_bm25(query_tokens, bm25_topn, self.bm25_enabled, kb_bm25_index, kb_bm25_chunk_ids)
            vector_ranked = _rag_api().rank_dense(
                query,
                vector_topn,
                self.vector_enabled,
                self.embedding_service,
                kb_vector_chunk_ids,
                kb_vector_matrix,
                None,
            )
            fused = _rag_api().rrf_fusion(bm25_ranked, vector_ranked, fusion_k)[:max(1, rerank_topk)]
            rerank_runtime: Dict[str, Any] = {}
            reranked = _rag_api().rerank(query, query_tokens, fused, bm25_ranked, vector_ranked,
                              self.chunk_lookup, self.chunk_terms, self._cross_encoder_state, self.cross_encoder_model_name, rerank_runtime)
            reranked = self._apply_workflow_category_weights(reranked, workflow_stage)
        else:
            bm25_ranked = []
            vector_ranked = []
            fused = []
            reranked = []
            rerank_runtime = None
        retrieval_ms = round((time.perf_counter() - retrieval_started_at) * 1000, 2)
                          
        # FR-15: 可引用性阈值过滤
        evidence = [hit for hit in reranked[:max(1, rerank_topm)] if hit.get("rerank", 0.0) > 0.05]

        citations = [
            make_citation(self.repo, hit, persist=save_citations, message_id=assistant_message_id)
            for hit in evidence
        ] if save_citations else []
        evidence_count = len(citations if save_citations else evidence)
        response_mode = resolve_response_mode(intent, evidence_count)
        workflow_payload = build_labor_workflow_payload(
            query=user_query_for_answer or query,
            case_profile=case_profile,
            intent=intent,
            response_mode=response_mode,
            evidence_count=evidence_count,
        )
        answer = ""
        generation_started_at = time.perf_counter()
        if generate_answer_flag:
            answer = generate_answer(
                query=user_query_for_answer or query,
                citation_like=citations if save_citations else evidence,
                llm=llm or {},
                history_messages=history_messages or [],
                summary_text=summary_text,
                intent=intent,
                response_mode=response_mode,
                case_profile_summary=case_profile_summary,
                follow_up_fields=workflow_payload.get("follow_up_fields") or follow_up_fields or [],
                workflow_payload=workflow_payload,
            )
        generation_ms = round((time.perf_counter() - generation_started_at) * 1000, 2)
        citation_payload = citations if save_citations else evidence
        citation_coverage = inspect_citation_coverage(answer, citation_payload) if answer else None
        total_ms = round((time.perf_counter() - total_started_at) * 1000, 2)
        return {
            "answer_md": answer,
            "citations": citations,
            "intent": intent,
            "response_mode": response_mode,
            "evidence_count": evidence_count,
            "workflow": workflow_payload,
            "debug": {
                "bm25": bm25_ranked,
                "vector": vector_ranked,
                "fusion": fused,
                "rerank": reranked,
                "runtime": {
                    "embedding": self._describe_embedding_runtime(),
                    "rerank": rerank_runtime,
                    "timings_ms": {
                        "retrieval_total": retrieval_ms,
                        "generation": generation_ms,
                        "total": total_ms,
                    },
                    "empty_recall": not bool(reranked),
                    "empty_evidence": not bool(evidence),
                },
                "citation_coverage": citation_coverage,
            },
        }

    async def retrieve_stream(self, query, kb_id, bm25_topn=50, vector_topn=50, fusion_k=60,
                 rerank_topk=30, rerank_topm=8, save_citations=True,
                 llm=None, history_messages=None, summary_text="",
                 user_query_for_answer=None, assistant_message_id=None, intent="legal_query",
                 case_profile_summary="", follow_up_fields=None,
                 case_profile=None, workflow_stage="intake"):
        total_started_at = time.perf_counter()
        if intent != "legal_query":
            response_mode = resolve_response_mode(intent, 0)
            workflow_payload = build_labor_workflow_payload(
                query=user_query_for_answer or query,
                case_profile=case_profile,
                intent=intent,
                response_mode=response_mode,
                evidence_count=0,
            )
            yield {
                "type": "metadata",
                "citations": [],
                "intent": intent,
                "response_mode": response_mode,
                "evidence_count": 0,
                "workflow": workflow_payload,
                "debug": {
                    "bm25": [],
                    "vector": [],
                    "fusion": [],
                    "rerank": [],
                    "runtime": {
                        "embedding": self._describe_embedding_runtime(),
                        "rerank": None,
                        "timings_ms": {
                            "retrieval_total": 0.0,
                            "generation": None,
                            "total": round((time.perf_counter() - total_started_at) * 1000, 2),
                        },
                        "empty_recall": True,
                        "empty_evidence": True,
                    },
                },
            }
            async for chunk in generate_answer_stream(
                query=user_query_for_answer or query,
                citation_like=[],
                llm=llm or {},
                history_messages=history_messages or [],
                summary_text=summary_text,
                intent=intent,
                response_mode=response_mode,
                case_profile_summary=case_profile_summary,
                follow_up_fields=workflow_payload.get("follow_up_fields") or follow_up_fields or [],
                workflow_payload=workflow_payload,
            ):
                yield {"type": "chunk", "content": chunk}
            return

        chunk_ids = self._get_kb_chunk_ids(kb_id)
        query_tokens = tokenize(query)
        if not query_tokens:
            raise ValueError("查询内容为空或不可解析。")

        retrieval_started_at = time.perf_counter()
        if chunk_ids:
            kb_bm25_index, kb_bm25_chunk_ids = self._build_kb_bm25_index(kb_id)
            kb_vector_chunk_ids, kb_vector_matrix = self._build_kb_vector_state(kb_id)
            bm25_ranked = _rag_api().rank_bm25(query_tokens, bm25_topn, self.bm25_enabled, kb_bm25_index, kb_bm25_chunk_ids)
            vector_ranked = _rag_api().rank_dense(
                query,
                vector_topn,
                self.vector_enabled,
                self.embedding_service,
                kb_vector_chunk_ids,
                kb_vector_matrix,
                None,
            )
            fused = _rag_api().rrf_fusion(bm25_ranked, vector_ranked, fusion_k)[:max(1, rerank_topk)]
            rerank_runtime: Dict[str, Any] = {}
            reranked = _rag_api().rerank(query, query_tokens, fused, bm25_ranked, vector_ranked,
                              self.chunk_lookup, self.chunk_terms, self._cross_encoder_state, self.cross_encoder_model_name, rerank_runtime)
            reranked = self._apply_workflow_category_weights(reranked, workflow_stage)
        else:
            bm25_ranked = []
            vector_ranked = []
            fused = []
            reranked = []
            rerank_runtime = None
        retrieval_ms = round((time.perf_counter() - retrieval_started_at) * 1000, 2)
        
        # FR-15: 可引用性阈值过滤 (过滤掉 rerank_score <= 0.2 或相关度极低的切片)
        evidence = [hit for hit in reranked[:max(1, rerank_topm)] if hit.get("rerank", 0.0) > 0.05]

        citations = [
            make_citation(self.repo, hit, persist=save_citations, message_id=assistant_message_id)
            for hit in evidence
        ] if save_citations else []
        evidence_count = len(citations if save_citations else evidence)
        response_mode = resolve_response_mode(intent, evidence_count)
        workflow_payload = build_labor_workflow_payload(
            query=user_query_for_answer or query,
            case_profile=case_profile,
            intent=intent,
            response_mode=response_mode,
            evidence_count=evidence_count,
        )
        
        yield {
            "type": "metadata",
            "citations": citations,
            "intent": intent,
            "response_mode": response_mode,
            "evidence_count": evidence_count,
            "workflow": workflow_payload,
            "debug": {
                "bm25": bm25_ranked,
                "vector": vector_ranked,
                "fusion": fused,
                "rerank": reranked,
                "runtime": {
                    "embedding": self._describe_embedding_runtime(),
                    "rerank": rerank_runtime,
                    "timings_ms": {
                        "retrieval_total": retrieval_ms,
                        "generation": None,
                        "total": round((time.perf_counter() - total_started_at) * 1000, 2),
                    },
                    "empty_recall": not bool(reranked),
                    "empty_evidence": not bool(evidence),
                },
                "citation_coverage": None,
            },
        }
        
        async for chunk in generate_answer_stream(
            query=user_query_for_answer or query,
            citation_like=citations if save_citations else evidence,
            llm=llm or {},
            history_messages=history_messages or [],
            summary_text=summary_text,
            intent=intent,
            response_mode=response_mode,
            case_profile_summary=case_profile_summary,
            follow_up_fields=workflow_payload.get("follow_up_fields") or follow_up_fields or [],
            workflow_payload=workflow_payload,
        ):
            yield {"type": "chunk", "content": chunk}



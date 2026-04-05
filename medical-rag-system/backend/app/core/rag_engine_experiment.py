"""实验评测 mixin。"""

from __future__ import annotations

import hashlib
import json
import uuid
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.core.runtime_profile import describe_runtime_profile

from .chunker import CHUNK_STRATEGY_VERSION
from .text_utils import now_iso, tokenize

EXPERIMENT_SCHEMA_VERSION = "retrieval_benchmark_v2"


def _rag_api():
    from app.core import rag_engine as rag_api
    return rag_api


class LegalRagExperimentMixin:
    # ─── 实验评测 ────────────────────────────────────────
    def run_experiment(self, kb_id, dataset, topn, fusion, rerank, dataset_version: Optional[str] = None):
        if not dataset:
            raise ValueError("实验数据集不能为空。")
        self._ensure_knowledge_base_exists(kb_id)

        rerank_options = rerank or {}
        metrics_totals = {
            "bm25_only": {
                "recall@5": 0.0,
                "mrr": 0.0,
                "hit@5": 0.0,
                "top1_hit": 0.0,
                "exact_chunk_hit@5_sum": 0.0,
                "exact_chunk_top1_hit_sum": 0.0,
                "exact_chunk_labeled_cases": 0,
            },
            "vector_only": {
                "recall@5": 0.0,
                "mrr": 0.0,
                "hit@5": 0.0,
                "top1_hit": 0.0,
                "exact_chunk_hit@5_sum": 0.0,
                "exact_chunk_top1_hit_sum": 0.0,
                "exact_chunk_labeled_cases": 0,
            },
            "hybrid_no_rerank": {
                "recall@5": 0.0,
                "mrr": 0.0,
                "hit@5": 0.0,
                "top1_hit": 0.0,
                "exact_chunk_hit@5_sum": 0.0,
                "exact_chunk_top1_hit_sum": 0.0,
                "exact_chunk_labeled_cases": 0,
            },
            "hybrid_rerank": {
                "recall@5": 0.0,
                "mrr": 0.0,
                "hit@5": 0.0,
                "top1_hit": 0.0,
                "exact_chunk_hit@5_sum": 0.0,
                "exact_chunk_top1_hit_sum": 0.0,
                "exact_chunk_labeled_cases": 0,
            },
        }
        case_results = []
        rerank_runtime_summary: Dict[str, Any] = {}

        for case_index, case in enumerate(dataset, start=1):
            query = case["query"]
            relevant_chunk_ids = set(case.get("relevant_chunk_ids", []))
            relevant_doc_ids = set(case.get("relevant_doc_ids", []))
            if not relevant_chunk_ids and not relevant_doc_ids:
                raise ValueError("每个实验样本至少需要 relevant_chunk_ids 或 relevant_doc_ids。")

            group_rankings, rerank_runtime = self._build_experiment_group_rankings(
                kb_id=kb_id,
                query=query,
                topn=topn,
                fusion=fusion,
                rerank_options=rerank_options,
            )
            rerank_runtime_summary = self._merge_runtime_summary(rerank_runtime_summary, rerank_runtime)
            case_group_results: Dict[str, Any] = {}
            for group_name, ranking_entries in group_rankings.items():
                evaluation = self._evaluate_experiment_group(
                    ranking_entries,
                    relevant_chunk_ids=relevant_chunk_ids,
                    relevant_doc_ids=relevant_doc_ids,
                )
                case_group_results[group_name] = {
                    **evaluation,
                    "top5_chunk_ids": [item["chunk_id"] for item in ranking_entries],
                    "top5_doc_ids": [item["doc_id"] for item in ranking_entries],
                    "entries": ranking_entries,
                }
                metrics_totals[group_name]["recall@5"] += evaluation["recall@5"]
                metrics_totals[group_name]["mrr"] += evaluation["mrr"]
                metrics_totals[group_name]["hit@5"] += evaluation["hit@5"]
                metrics_totals[group_name]["top1_hit"] += evaluation["top1_hit"]
                if evaluation["exact_chunk_labeled"]:
                    metrics_totals[group_name]["exact_chunk_hit@5_sum"] += evaluation["exact_chunk_hit@5"] or 0.0
                    metrics_totals[group_name]["exact_chunk_top1_hit_sum"] += evaluation["exact_chunk_top1_hit"] or 0.0
                    metrics_totals[group_name]["exact_chunk_labeled_cases"] += 1

            case_results.append(
                {
                    "case_id": case.get("case_id") or f"case_{case_index:02d}",
                    "query": query,
                    "relevant_chunk_ids": sorted(relevant_chunk_ids),
                    "relevant_doc_ids": sorted(relevant_doc_ids),
                    "notes": case.get("notes"),
                    "groups": case_group_results,
                    "baseline_top5": case_group_results["vector_only"]["top5_chunk_ids"],
                    "improved_top5": case_group_results["hybrid_rerank"]["top5_chunk_ids"],
                    "baseline_recall@5": case_group_results["vector_only"]["recall@5"],
                    "baseline_mrr": case_group_results["vector_only"]["mrr"],
                    "improved_recall@5": case_group_results["hybrid_rerank"]["recall@5"],
                    "improved_mrr": case_group_results["hybrid_rerank"]["mrr"],
                }
            )

        total_cases = len(dataset)
        groups_metrics = {
            name: {
                "recall@5": round(values["recall@5"] / total_cases, 4),
                "mrr": round(values["mrr"] / total_cases, 4),
                "hit@5": round(values["hit@5"] / total_cases, 4),
                "top1_hit": round(values["top1_hit"] / total_cases, 4),
                "exact_chunk_hit@5": (
                    round(values["exact_chunk_hit@5_sum"] / values["exact_chunk_labeled_cases"], 4)
                    if values["exact_chunk_labeled_cases"]
                    else None
                ),
                "exact_chunk_top1_hit": (
                    round(values["exact_chunk_top1_hit_sum"] / values["exact_chunk_labeled_cases"], 4)
                    if values["exact_chunk_labeled_cases"]
                    else None
                ),
                "exact_chunk_labeled_cases": values["exact_chunk_labeled_cases"],
                "total_cases": total_cases,
            }
            for name, values in metrics_totals.items()
        }

        resolved_dataset_version = dataset_version or self._compute_dataset_version(dataset)
        created_at = now_iso()
        embedding_runtime = self.embedding_service.describe_runtime()
        rerank_runtime = rerank_runtime_summary or self._default_rerank_runtime()
        config = {
            "evaluation_schema_version": EXPERIMENT_SCHEMA_VERSION,
            "kb_id": kb_id,
            "dataset_version": resolved_dataset_version,
            "corpus_version": self._get_corpus_version(kb_id),
            "chunk_strategy_version": CHUNK_STRATEGY_VERSION,
            "runtime_profile": describe_runtime_profile(),
            "vector_backend": settings.VECTOR_DB_BACKEND,
            "embedding_provider": embedding_runtime.get("effective_provider"),
            "embedding_model": embedding_runtime.get("effective_model"),
            "embedding_configured_provider": embedding_runtime.get("configured_provider"),
            "embedding_configured_model": embedding_runtime.get("configured_model"),
            "embedding_service_name": embedding_runtime.get("service_name"),
            "embedding_fallback_active": embedding_runtime.get("fallback_active", False),
            "embedding_fallback_reason": embedding_runtime.get("fallback_reason"),
            "rerank_provider": rerank_runtime.get("effective_provider"),
            "rerank_model": rerank_runtime.get("effective_model"),
            "rerank_configured_provider": rerank_runtime.get("configured_provider"),
            "rerank_configured_model": rerank_runtime.get("configured_model"),
            "rerank_fallback_active": rerank_runtime.get("fallback_active", False),
            "rerank_fallback_reason": rerank_runtime.get("fallback_reason"),
            "topn": topn,
            "fusion": fusion,
            "rerank": rerank_options,
        }
        metrics = {
            "groups": groups_metrics,
            "baseline": groups_metrics["vector_only"],
            "improved": groups_metrics["hybrid_rerank"],
            "total_cases": total_cases,
            "cases": case_results,
        }
        run_id = f"run_{uuid.uuid4().hex[:12]}"
        mode = "four_group_retrieval_benchmark"
        self.repo.save_run(run_id, kb_id, mode, config, metrics, created_at)
        return {
            "schema_version": EXPERIMENT_SCHEMA_VERSION,
            "run_id": run_id,
            "mode": mode,
            "config": config,
            "metrics": metrics,
            "created_at": created_at,
        }

    def get_run(self, kb_id, run_id):
        run = self.repo.get_run(run_id, kb_id=kb_id)
        if run is None:
            raise KeyError("实验运行记录不存在")
        return {"run_id": run["run_id"], "mode": run["mode"], "config": run["config"],
                "metrics": run["metrics"], "created_at": run["created_at"]}

    def list_runs(self, kb_id, limit=20):
        items = self.repo.list_runs(limit=limit, kb_id=kb_id)
        return {"items": [{"run_id": i["run_id"], "mode": i["mode"], "config": i["config"],
                           "metrics": i["metrics"], "created_at": i["created_at"]} for i in items]}

    def _build_experiment_group_rankings(self, kb_id, query, topn, fusion, rerank_options):
        query_tokens = tokenize(query)
        if not query_tokens:
            raise ValueError("查询内容为空或不可解析。")

        kb_bm25_index, kb_bm25_chunk_ids = self._build_kb_bm25_index(kb_id)
        kb_vector_chunk_ids, kb_vector_matrix = self._build_kb_vector_state(kb_id)
        bm25_ranked = _rag_api().rank_bm25(
            query_tokens,
            topn.get("bm25", settings.TOPN_BM25),
            self.bm25_enabled,
            kb_bm25_index,
            kb_bm25_chunk_ids,
        )
        vector_ranked = _rag_api().rank_dense(
            query,
            topn.get("vector", settings.TOPN_VECTOR),
            self.vector_enabled,
            self.embedding_service,
            kb_vector_chunk_ids,
            kb_vector_matrix,
            None,
        )
        fused = _rag_api().rrf_fusion(bm25_ranked, vector_ranked, fusion.get("k", settings.FUSION_K))[
            : max(5, rerank_options.get("topk", settings.RERANK_TOPK))
        ]
        rerank_runtime: Dict[str, Any] = {}
        reranked = _rag_api().rerank(
            query,
            query_tokens,
            fused,
            bm25_ranked,
            vector_ranked,
            self.chunk_lookup,
            self.chunk_terms,
            self._cross_encoder_state,
            self.cross_encoder_model_name,
            rerank_runtime,
        )

        bm25_map = {item["chunk_id"]: float(item.get("score", 0.0)) for item in bm25_ranked}
        vector_map = {item["chunk_id"]: float(item.get("score", 0.0)) for item in vector_ranked}
        rrf_map = {item["chunk_id"]: float(item.get("rrf", 0.0)) for item in fused}
        rerank_map = {item["chunk_id"]: float(item.get("rerank", 0.0)) for item in reranked}

        return (
            {
                "bm25_only": self._serialize_ranking_entries(bm25_ranked[:5], bm25_map, vector_map, rrf_map, rerank_map),
                "vector_only": self._serialize_ranking_entries(vector_ranked[:5], bm25_map, vector_map, rrf_map, rerank_map),
                "hybrid_no_rerank": self._serialize_ranking_entries(fused[:5], bm25_map, vector_map, rrf_map, rerank_map),
                "hybrid_rerank": self._serialize_ranking_entries(reranked[:5], bm25_map, vector_map, rrf_map, rerank_map),
            },
            rerank_runtime,
        )

    def _default_rerank_runtime(self) -> Dict[str, Any]:
        configured_provider = (settings.RERANK_PROVIDER or "").strip().lower() or "cross-encoder"
        configured_model = (
            settings.SILICONFLOW_RERANK_MODEL
            if configured_provider == "siliconflow"
            else self.cross_encoder_model_name
            if configured_provider not in {"heuristic", "none", "disabled", "simple"}
            else "heuristic"
        )
        return {
            "configured_provider": configured_provider,
            "configured_model": configured_model,
            "effective_provider": "heuristic" if configured_provider in {"heuristic", "none", "disabled", "simple"} else configured_provider,
            "effective_model": "heuristic" if configured_provider in {"heuristic", "none", "disabled", "simple"} else configured_model,
            "fallback_active": False,
            "fallback_reason": None,
        }

    def _merge_runtime_summary(self, current: Dict[str, Any], latest: Dict[str, Any]) -> Dict[str, Any]:
        if not latest:
            return current
        if not current:
            return dict(latest)

        merged = dict(current)
        if latest.get("effective_provider"):
            merged["effective_provider"] = latest.get("effective_provider")
        if latest.get("effective_model"):
            merged["effective_model"] = latest.get("effective_model")
        merged["configured_provider"] = latest.get("configured_provider", merged.get("configured_provider"))
        merged["configured_model"] = latest.get("configured_model", merged.get("configured_model"))
        merged["fallback_active"] = bool(current.get("fallback_active") or latest.get("fallback_active"))
        merged["fallback_reason"] = latest.get("fallback_reason") or current.get("fallback_reason")
        return merged

    def _serialize_ranking_entries(self, ranking_items, bm25_map, vector_map, rrf_map, rerank_map):
        entries = []
        for rank, item in enumerate(ranking_items, start=1):
            chunk_id = item.get("chunk_id")
            chunk = self.chunk_lookup.get(chunk_id)
            if chunk is None:
                continue
            entries.append(
                {
                    "rank": rank,
                    "chunk_id": chunk_id,
                    "doc_id": chunk.doc_id,
                    "section": chunk.section,
                    "article_no": chunk.article_no,
                    "snippet": chunk.chunk_text[:200],
                    "matched_relevant_chunk": False,
                    "matched_relevant_doc": False,
                    "scores": {
                        "bm25": round(float(bm25_map.get(chunk_id, 0.0)), 6),
                        "vector": round(float(vector_map.get(chunk_id, 0.0)), 6),
                        "rrf": round(float(rrf_map.get(chunk_id, 0.0)), 6),
                        "rerank": round(float(rerank_map.get(chunk_id, 0.0)), 6),
                    },
                }
            )
        return entries

    def _evaluate_experiment_group(self, ranking_entries, *, relevant_chunk_ids, relevant_doc_ids):
        uses_chunk_labels = bool(relevant_chunk_ids)
        relevant_count = max(1, len(relevant_chunk_ids) if uses_chunk_labels else len(relevant_doc_ids))
        matched_targets = set()
        first_hit_rank = None
        exact_chunk_first_hit_rank = None

        for entry in ranking_entries:
            matched_chunk = entry["chunk_id"] in relevant_chunk_ids
            matched_doc = entry["doc_id"] in relevant_doc_ids
            entry["matched_relevant_chunk"] = matched_chunk
            entry["matched_relevant_doc"] = matched_doc
            hit = matched_chunk if uses_chunk_labels else matched_doc
            if hit:
                target = entry["chunk_id"] if uses_chunk_labels else entry["doc_id"]
                matched_targets.add(target)
                if first_hit_rank is None:
                    first_hit_rank = entry["rank"]
            if matched_chunk and exact_chunk_first_hit_rank is None:
                exact_chunk_first_hit_rank = entry["rank"]

        recall = len(matched_targets) / relevant_count
        hit_at_5 = 1.0 if first_hit_rank is not None else 0.0
        mrr = 0.0 if first_hit_rank is None else 1.0 / first_hit_rank
        top1_hit = 1.0 if first_hit_rank == 1 else 0.0
        exact_chunk_labeled = bool(relevant_chunk_ids)
        return {
            "recall@5": round(recall, 4),
            "hit@5": round(hit_at_5, 4),
            "mrr": round(mrr, 4),
            "top1_hit": round(top1_hit, 4),
            "first_hit_rank": first_hit_rank,
            "exact_chunk_labeled": exact_chunk_labeled,
            "exact_chunk_hit@5": round(1.0 if exact_chunk_first_hit_rank is not None else 0.0, 4) if exact_chunk_labeled else None,
            "exact_chunk_top1_hit": round(1.0 if exact_chunk_first_hit_rank == 1 else 0.0, 4) if exact_chunk_labeled else None,
            "exact_chunk_first_hit_rank": exact_chunk_first_hit_rank,
        }

    def _compute_dataset_version(self, dataset) -> str:
        normalized_cases = []
        for index, case in enumerate(dataset, start=1):
            normalized_cases.append(
                {
                    "case_id": case.get("case_id") or f"case_{index:02d}",
                    "query": case["query"],
                    "relevant_chunk_ids": sorted(case.get("relevant_chunk_ids", [])),
                    "relevant_doc_ids": sorted(case.get("relevant_doc_ids", [])),
                    "notes": case.get("notes") or "",
                }
            )
        raw = json.dumps(normalized_cases, ensure_ascii=False, sort_keys=True)
        return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]

    def _get_corpus_version(self, kb_id: str) -> str:
        docs = self.repo.list_documents(include_text=False, kb_id=kb_id)
        parts = []
        for doc in docs:
            if doc.get("parse_status") != "indexed":
                continue
            source_fingerprint = doc.get("source_fingerprint") or f"legacy:{doc['doc_id']}"
            strategy_version = doc.get("chunk_strategy_version") or CHUNK_STRATEGY_VERSION
            parts.append(f"{source_fingerprint}:{strategy_version}")
        raw = "|".join(sorted(parts)) or "empty_corpus"
        return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]

    def _indexed_chunks(self, kb_id: Optional[str] = None):
        with self._lock:
            if kb_id:
                return [self.chunk_lookup[chunk_id] for chunk_id in self._get_kb_chunk_ids(kb_id) if chunk_id in self.chunk_lookup]
            return list(self.chunk_lookup.values())



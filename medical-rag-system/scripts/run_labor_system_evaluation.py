from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from admin_credentials import resolve_admin_credentials
from api_helpers import (
    DEFAULT_ADMIN_EMAIL,
    DEFAULT_API_BASE,
    DEFAULT_DEMO_KB_NAMES,
    DEMO_DOC_TITLE_HINTS,
    build_case_profile_patch,
    choose_knowledge_base,
    create_chat_session,
    list_documents,
    load_health,
    login,
    normalize_kb_name,
    open_api_client,
    patch_case_profile,
    send_session_message,
)
from experiment_utils import compute_corpus_version_from_docs, load_dataset_metadata, resolve_relevant_doc_ids
from labor_eval_utils import (
    DEFAULT_DATASET_PATH,
    REPO_ROOT,
    build_failure_examples,
    compute_labor_dataset_version,
    issue_codes_to_labels,
    load_labor_cases,
    normalize_issue_labels,
    summarize_boolean_accuracy,
)


SYSTEM_EVAL_SCHEMA_VERSION = "labor_system_eval_v2"
PAPER_KB_NAMES = ("劳动争议论文语料库",)

DEFAULT_REPORT_PATH = REPO_ROOT / "docs" / "labor-system-evaluation.md"
DEFAULT_JSON_PATH = REPO_ROOT / "docs" / "labor-system-evaluation.json"


def evaluate_system(
    *,
    cases: list[dict[str, Any]],
    api_base: str,
    email: str,
    password: str,
    kb_id: str | None,
    preferred_kb_names: tuple[str, ...] = DEFAULT_DEMO_KB_NAMES,
    title_hints: tuple[str, ...] = DEMO_DOC_TITLE_HINTS,
) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    with open_api_client(api_base, timeout=90.0) as client:
        health_payload = load_health(client)
        login(client, email=email, password=password)
        kb = choose_knowledge_base(
            client,
            preferred_kb_id=kb_id,
            preferred_names=preferred_kb_names,
            title_hints=title_hints,
        )
        docs = list_documents(client, kb["kb_id"])
        resolved_cases = {
            item["case_id"]: {
                "relevant_doc_ids": item["relevant_doc_ids"],
                "relevant_chunk_ids": item["relevant_chunk_ids"],
            }
            for item in resolve_relevant_doc_ids(cases, docs)
        }

        details: list[dict[str, Any]] = []
        latest_embedding_runtime = health_payload.get("embedding_runtime")
        latest_rerank_runtime = None
        for case in cases:
            expected_issue_labels = issue_codes_to_labels(case.get("expected_issue_codes", []))
            resolved_case = resolved_cases.get(case["case_id"], {})
            relevant_doc_ids = resolved_case.get("relevant_doc_ids", [])
            relevant_chunk_ids = resolved_case.get("relevant_chunk_ids", [])
            try:
                session_id = create_chat_session(client, kb_id=kb["kb_id"], title=f"system-eval-{case['case_id']}")
                patch_payload = build_case_profile_patch(case.get("profile"))
                if patch_payload:
                    patch_case_profile(client, session_id=session_id, patch=patch_payload)
                payload = send_session_message(
                    client,
                    session_id=session_id,
                    query=case["query"],
                    request_timeout=180.0,
                )
            except Exception as exc:
                details.append(
                    {
                        "case_id": case["case_id"],
                        "query": case["query"],
                        "expected_stage": case.get("expected_workflow_stage"),
                        "actual_stage": None,
                        "expected_issue_labels": expected_issue_labels,
                        "actual_issue_labels": [],
                        "expected_can_estimate_compensation": case.get("expected_can_estimate_compensation"),
                        "actual_can_estimate_compensation": None,
                        "workflow_match": False,
                        "issue_match": False,
                        "compensation_match": False,
                        "relevant_doc_ids": relevant_doc_ids,
                        "relevant_chunk_ids": relevant_chunk_ids,
                        "citation_doc_ids": [],
                        "citation_chunk_ids": [],
                        "top3_citation_doc_ids": [],
                        "top3_citation_chunk_ids": [],
                        "citation_hit": False,
                        "top1_citation_hit": False,
                        "citation_precision@3": 0.0,
                        "exact_chunk_hit@3": None,
                        "citation_count": 0,
                        "citation_has_any_reference": False,
                        "citation_valid_reference_count": 0,
                        "empty_recall": True,
                        "retrieval_ms": None,
                        "generation_ms": None,
                        "total_ms": None,
                        "request_error": str(exc),
                    }
                )
                continue

            debug_payload = payload.get("debug") or {}
            runtime_payload = debug_payload.get("runtime") or {}
            citation_coverage = debug_payload.get("citation_coverage") or {}
            actual_issue_labels = normalize_issue_labels(payload.get("identified_issues"))
            cited_doc_ids = [item.get("doc_id") for item in (payload.get("citations") or []) if item.get("doc_id")]
            cited_chunk_ids = [item.get("chunk_id") for item in (payload.get("citations") or []) if item.get("chunk_id")]
            top3_citation_doc_ids = cited_doc_ids[:3]
            top3_citation_chunk_ids = cited_chunk_ids[:3]
            citation_hit = any(doc_id in set(relevant_doc_ids) for doc_id in cited_doc_ids)
            top1_citation_hit = bool(top3_citation_doc_ids[:1]) and top3_citation_doc_ids[0] in set(relevant_doc_ids)
            citation_precision_at_3 = _precision_at_k(top3_citation_doc_ids, relevant_doc_ids, k=3)
            exact_chunk_hit = _exact_chunk_hit(top3_citation_chunk_ids, relevant_chunk_ids)
            retrieval_entries = debug_payload.get("rerank") or []
            latest_embedding_runtime = runtime_payload.get("embedding") or latest_embedding_runtime
            latest_rerank_runtime = runtime_payload.get("rerank") or latest_rerank_runtime
            detail = {
                "case_id": case["case_id"],
                "query": case["query"],
                "expected_stage": case.get("expected_workflow_stage"),
                "actual_stage": payload.get("workflow_stage"),
                "expected_issue_labels": expected_issue_labels,
                "actual_issue_labels": actual_issue_labels,
                "expected_can_estimate_compensation": case.get("expected_can_estimate_compensation"),
                "actual_can_estimate_compensation": payload.get("can_estimate_compensation"),
                "workflow_match": payload.get("workflow_stage") == case.get("expected_workflow_stage"),
                "issue_match": actual_issue_labels == expected_issue_labels,
                "compensation_match": payload.get("can_estimate_compensation") == case.get("expected_can_estimate_compensation"),
                "relevant_doc_ids": relevant_doc_ids,
                "relevant_chunk_ids": relevant_chunk_ids,
                "citation_doc_ids": cited_doc_ids,
                "citation_chunk_ids": cited_chunk_ids,
                "top3_citation_doc_ids": top3_citation_doc_ids,
                "top3_citation_chunk_ids": top3_citation_chunk_ids,
                "citation_hit": citation_hit,
                "top1_citation_hit": top1_citation_hit,
                "citation_precision@3": citation_precision_at_3,
                "exact_chunk_hit@3": exact_chunk_hit,
                "citation_count": len(payload.get("citations") or []),
                "citation_has_any_reference": bool(citation_coverage.get("has_any_reference")),
                "citation_valid_reference_count": int(citation_coverage.get("valid_reference_count") or 0),
                "empty_recall": len(retrieval_entries) == 0,
                "retrieval_ms": runtime_payload.get("timings_ms", {}).get("retrieval_total"),
                "generation_ms": runtime_payload.get("timings_ms", {}).get("generation"),
                "total_ms": runtime_payload.get("timings_ms", {}).get("total"),
                "request_error": None,
            }
            details.append(detail)

        metrics = {
            "workflow_stage_accuracy": summarize_boolean_accuracy(details, "workflow_match"),
            "issue_extraction_accuracy": summarize_boolean_accuracy(details, "issue_match"),
            "compensation_eligibility_accuracy": summarize_boolean_accuracy(details, "compensation_match"),
            "citation_hit_rate": summarize_boolean_accuracy(details, "citation_hit"),
            "citation_top1_hit_rate": summarize_boolean_accuracy(details, "top1_citation_hit"),
            "citation_reference_rate": summarize_boolean_accuracy(details, "citation_has_any_reference"),
            "citation_precision@3": round(_mean_numeric(details, "citation_precision@3"), 4),
            "exact_chunk_hit@3": _mean_optional_numeric(details, "exact_chunk_hit@3"),
            "exact_chunk_labeled_cases": sum(1 for item in details if item.get("exact_chunk_hit@3") is not None),
            "empty_recall_rate": summarize_boolean_accuracy(details, "empty_recall"),
            "avg_retrieval_ms": round(_mean_numeric(details, "retrieval_ms"), 2),
            "avg_generation_ms": round(_mean_numeric(details, "generation_ms"), 2),
            "avg_total_ms": round(_mean_numeric(details, "total_ms"), 2),
        }
        kb_meta = {
            "kb_id": kb["kb_id"],
            "kb_name": normalize_kb_name(kb.get("name"), fallback=kb.get("name") or "知识库"),
            "runtime_profile": health_payload.get("runtime_profile"),
            "document_count": len(docs),
            "corpus_version": compute_corpus_version_from_docs(docs),
            "chunk_strategy_version": _resolve_chunk_strategy_version(docs),
        }
        runtime_meta = {
            "embedding_runtime": latest_embedding_runtime,
            "rerank_runtime": latest_rerank_runtime,
        }
        manual_review_queue = build_manual_review_queue(details)
        return metrics, details, kb_meta, runtime_meta, manual_review_queue


def build_manual_review_queue(details: list[dict[str, Any]], limit: int = 20) -> list[dict[str, Any]]:
    queue: list[dict[str, Any]] = []
    seen_case_ids: set[str] = set()

    def push(item: dict[str, Any], reason: str) -> None:
        case_id = str(item.get("case_id"))
        if case_id in seen_case_ids:
            return
        seen_case_ids.add(case_id)
        queue.append(
            {
                "case_id": case_id,
                "query": item.get("query"),
                "reason": reason,
                "actual_stage": item.get("actual_stage"),
                "citation_precision@3": item.get("citation_precision@3"),
                "citation_count": item.get("citation_count"),
            }
        )

    for item in details:
        if not item.get("workflow_match") or not item.get("issue_match") or not item.get("compensation_match"):
            push(item, "自动指标失败样本")
            if len(queue) >= limit:
                return queue

    for item in sorted(details, key=lambda value: float(value.get("citation_precision@3") or 0.0)):
        if (item.get("citation_precision@3") or 0.0) < 0.67:
            push(item, "引用精度较低，建议人工核对")
            if len(queue) >= limit:
                return queue

    preferred_stages = ("clarify", "issue_identification", "compensation_estimate", "evidence_checklist", "action_plan", "summary")
    for stage in preferred_stages:
        for item in details:
            if item.get("actual_stage") == stage:
                push(item, f"代表性阶段样本：{stage}")
                if len(queue) >= limit:
                    return queue
    return queue


def _precision_at_k(predicted: list[str], relevant: list[str], *, k: int) -> float:
    topk = predicted[:k]
    if not topk:
        return 0.0
    relevant_set = set(relevant)
    hits = sum(1 for item in topk if item in relevant_set)
    return round(hits / len(topk), 4)


def _exact_chunk_hit(predicted: list[str], relevant_chunks: list[str]) -> float | None:
    if not relevant_chunks:
        return None
    relevant_set = set(relevant_chunks)
    return 1.0 if any(item in relevant_set for item in predicted) else 0.0


def _mean_numeric(details: list[dict[str, Any]], key: str) -> float:
    values = [float(item[key]) for item in details if item.get(key) is not None]
    if not values:
        return 0.0
    return sum(values) / len(values)


def _mean_optional_numeric(details: list[dict[str, Any]], key: str) -> float | None:
    values = [float(item[key]) for item in details if item.get(key) is not None]
    if not values:
        return None
    return round(sum(values) / len(values), 4)


def _resolve_chunk_strategy_version(docs: list[dict[str, Any]]) -> str:
    versions = sorted(
        {
            str(doc.get("chunk_strategy_version"))
            for doc in docs
            if doc.get("parse_status") == "indexed" and doc.get("chunk_strategy_version")
        }
    )
    if not versions:
        return "unknown"
    if len(versions) == 1:
        return versions[0]
    return f"mixed({', '.join(versions)})"


def render_markdown(
    *,
    dataset_size: int,
    dataset_version: str,
    dataset_metadata: dict[str, Any],
    sampled_from_size: int | None,
    metrics: dict[str, Any],
    details: list[dict[str, Any]],
    kb_meta: dict[str, Any],
    runtime_meta: dict[str, Any],
    manual_review_queue: list[dict[str, Any]],
) -> str:
    failures = build_failure_examples(details, "workflow_match", "issue_match", "compensation_match", "citation_hit")
    runtime_profile = kb_meta.get("runtime_profile") or {}
    embedding_runtime = runtime_meta.get("embedding_runtime") or {}
    rerank_runtime = runtime_meta.get("rerank_runtime") or {}
    lines = [
        "# 劳动争议系统端到端评测报告",
        "",
        f"- schema_version：`{SYSTEM_EVAL_SCHEMA_VERSION}`",
        f"- 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- 样本数：{dataset_size}",
        f"- dataset_version：`{dataset_version}`",
        f"- 知识库：`{kb_meta['kb_name']}` / `{kb_meta['kb_id']}`",
        f"- corpus_version：`{kb_meta.get('corpus_version', 'unknown')}`",
        f"- chunk_strategy_version：`{kb_meta.get('chunk_strategy_version', 'unknown')}`",
        "- 评测对象：真实 `/api/v1/chat/sessions/{session_id}/messages` 会话链路",
        "- 口径说明：本报告验证系统端到端阶段识别、争议点输出、赔偿测算前提和引用命中，不等同于离线四组检索对比实验。",
    ]
    if dataset_metadata:
        if dataset_metadata.get("dataset_name"):
            lines.append(f"- 数据集名称：`{dataset_metadata['dataset_name']}`")
        lines.append(f"- 数据集 schema：`{dataset_metadata.get('schema_version', 'unknown')}`")
        summary_parts = []
        if dataset_metadata.get("collection_method"):
            summary_parts.append(f"collection=`{dataset_metadata['collection_method']}`")
        if dataset_metadata.get("annotation_level"):
            summary_parts.append(f"annotation=`{dataset_metadata['annotation_level']}`")
        if dataset_metadata.get("source_type"):
            summary_parts.append(f"source=`{dataset_metadata['source_type']}`")
        if summary_parts:
            lines.append("- 数据集口径：" + " / ".join(summary_parts))
        owner_parts = []
        if dataset_metadata.get("labeler"):
            owner_parts.append(f"labeler=`{dataset_metadata['labeler']}`")
        if dataset_metadata.get("reviewer"):
            owner_parts.append(f"reviewer=`{dataset_metadata['reviewer']}`")
        if owner_parts:
            lines.append("- 标注责任：" + " / ".join(owner_parts))
    if sampled_from_size is not None:
        lines.append(f"- 子集说明：本次仅抽样前 `{dataset_size}` / `{sampled_from_size}` 条样本，用于 smoke 验证，不替代完整留档评测。")
    if runtime_profile:
        lines.append(
            "- 运行模式："
            f"`{runtime_profile.get('label')}` / "
            f"embedding(config)=`{runtime_profile.get('configured_embedding_provider')}` / "
            f"rerank(config)=`{runtime_profile.get('configured_rerank_provider')}`"
        )
    if embedding_runtime:
        lines.append(
            "- embedding 实际生效："
            f"`{embedding_runtime.get('effective_provider', 'unknown')}` / "
            f"`{embedding_runtime.get('effective_model', 'unknown')}` / "
            f"fallback=`{embedding_runtime.get('fallback_active', False)}`"
        )
    if rerank_runtime:
        lines.append(
            "- rerank 实际生效："
            f"`{rerank_runtime.get('effective_provider', 'unknown')}` / "
            f"`{rerank_runtime.get('effective_model', 'unknown')}` / "
            f"fallback=`{rerank_runtime.get('fallback_active', False)}`"
        )
    lines.extend(
        [
            "",
            "## 指标总览",
            f"- workflow stage accuracy：{metrics['workflow_stage_accuracy']:.4f}",
            f"- issue extraction accuracy：{metrics['issue_extraction_accuracy']:.4f}",
            f"- compensation eligibility accuracy：{metrics['compensation_eligibility_accuracy']:.4f}",
            f"- citation hit rate：{metrics['citation_hit_rate']:.4f}",
            f"- citation top1 hit rate：{metrics['citation_top1_hit_rate']:.4f}",
            f"- citation reference rate：{metrics['citation_reference_rate']:.4f}",
            f"- citation precision@3：{metrics['citation_precision@3']:.4f}",
            f"- exact chunk hit@3：{_format_optional_metric(metrics.get('exact_chunk_hit@3'), metrics.get('exact_chunk_labeled_cases', 0))}",
            f"- empty recall rate：{metrics['empty_recall_rate']:.4f}",
            f"- avg retrieval ms：{metrics['avg_retrieval_ms']:.2f}",
            f"- avg generation ms：{metrics['avg_generation_ms']:.2f}",
            f"- avg total ms：{metrics['avg_total_ms']:.2f}",
            "",
            "## 使用说明",
            "- 本报告用于答辩和论文里的系统级证据，不应和规则模块评测混写。",
            "- `citation hit rate` 只说明至少命中相关文档，不等于引用精准，因此应同时看 `citation precision@3`。",
            "",
            "## 人工抽检建议样本",
        ]
    )
    if not manual_review_queue:
        lines.append("- 无")
    else:
        for item in manual_review_queue:
            lines.append(
                f"- {item['case_id']}：{item['reason']} / stage={item.get('actual_stage')} / "
                f"citation_precision@3={item.get('citation_precision@3')} / query={item.get('query')}"
            )
    lines.extend(["", "## 失败样例"])
    if not failures:
        lines.append("- 无")
    else:
        for item in failures[:12]:
            lines.append(
                f"- {item['case_id']}：stage={item['actual_stage']} (expected {item['expected_stage']}), "
                f"issues={item['actual_issue_labels']} (expected {item['expected_issue_labels']}), "
                f"citation_hit={item['citation_hit']}, citation_precision@3={item['citation_precision@3']}, "
                f"cited={item['top3_citation_doc_ids']}, relevant={item['relevant_doc_ids']}"
            )
    return "\n".join(lines)


def _format_optional_metric(value: float | None, labeled_cases: int) -> str:
    if value is None:
        return f"n/a ({labeled_cases} labeled cases)"
    return f"{value:.4f}"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="运行劳动争议系统端到端评测")
    parser.add_argument("--dataset", default=str(DEFAULT_DATASET_PATH), help="评测数据集路径")
    parser.add_argument("--limit", type=int, default=None, help="仅评测前 N 条样本，用于 smoke 或抽样验证")
    parser.add_argument("--report-path", default=str(DEFAULT_REPORT_PATH), help="Markdown 报告输出路径")
    parser.add_argument("--json-path", default=str(DEFAULT_JSON_PATH), help="JSON 结果输出路径")
    parser.add_argument("--api-base", default=DEFAULT_API_BASE, help="后端 API 地址")
    parser.add_argument("--admin-email", default=DEFAULT_ADMIN_EMAIL, help="管理员邮箱")
    parser.add_argument("--admin-password", default=None, help="管理员密码")
    parser.add_argument("--kb-id", default=None, help="指定评测知识库 ID")
    parser.add_argument("--kb-profile", choices=["demo", "paper"], default="demo", help="优先选择的知识库 profile")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    all_cases = load_labor_cases(Path(args.dataset))
    dataset_metadata = load_dataset_metadata(Path(args.dataset))
    sampled_from_size = None
    if args.limit is not None:
        if args.limit <= 0:
            raise SystemExit("--limit 必须大于 0")
        sampled_from_size = len(all_cases)
        cases = all_cases[: args.limit]
    else:
        cases = all_cases
    admin_email, admin_password = resolve_admin_credentials(
        args.admin_email,
        args.admin_password,
        purpose="系统端到端评测",
    )
    preferred_kb_names = PAPER_KB_NAMES if args.kb_profile == "paper" else DEFAULT_DEMO_KB_NAMES
    title_hints = () if args.kb_profile == "paper" else DEMO_DOC_TITLE_HINTS
    metrics, details, kb_meta, runtime_meta, manual_review_queue = evaluate_system(
        cases=cases,
        api_base=args.api_base,
        email=admin_email,
        password=admin_password,
        kb_id=args.kb_id,
        preferred_kb_names=preferred_kb_names,
        title_hints=title_hints,
    )
    dataset_version = compute_labor_dataset_version(cases)
    markdown = render_markdown(
        dataset_size=len(cases),
        dataset_version=dataset_version,
        dataset_metadata=dataset_metadata,
        sampled_from_size=sampled_from_size,
        metrics=metrics,
        details=details,
        kb_meta=kb_meta,
        runtime_meta=runtime_meta,
        manual_review_queue=manual_review_queue,
    )
    Path(args.report_path).write_text(markdown, encoding="utf-8")
    Path(args.json_path).write_text(
        json.dumps(
            {
                "schema_version": SYSTEM_EVAL_SCHEMA_VERSION,
                "dataset_size": len(cases),
                "sampled_from_size": sampled_from_size,
                "dataset_version": dataset_version,
                "dataset_metadata": dataset_metadata,
                "corpus_version": kb_meta.get("corpus_version"),
                "chunk_strategy_version": kb_meta.get("chunk_strategy_version"),
                "runtime_profile": kb_meta.get("runtime_profile"),
                "embedding_runtime": runtime_meta.get("embedding_runtime"),
                "rerank_runtime": runtime_meta.get("rerank_runtime"),
                "metrics": metrics,
                "kb_meta": kb_meta,
                "runtime_meta": runtime_meta,
                "manual_review_queue": manual_review_queue,
                "details": details,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(markdown)


if __name__ == "__main__":
    main()

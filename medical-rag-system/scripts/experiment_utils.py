import csv
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List


RETRIEVAL_REPORT_SCHEMA_VERSION = "retrieval_benchmark_v2"


def load_dataset_payload(dataset_path: Path) -> Dict[str, Any]:
    raw = json.loads(dataset_path.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        return raw
    return {"dataset": raw}


def load_dataset(dataset_path: Path) -> List[Dict[str, Any]]:
    raw = load_dataset_payload(dataset_path)
    cases_raw = raw.get("dataset", raw)
    cases: List[Dict[str, Any]] = []
    for index, case in enumerate(cases_raw, start=1):
        cases.append(
            {
                "case_id": case.get("case_id") or f"case_{index:02d}",
                "query": case["query"],
                "relevant_doc_ids": list(case.get("relevant_doc_ids", [])),
                "relevant_chunk_ids": list(case.get("relevant_chunk_ids", [])),
                "notes": case.get("notes"),
            }
        )
    return cases


def load_dataset_metadata(dataset_path: Path) -> Dict[str, Any]:
    payload = load_dataset_payload(dataset_path)
    metadata = {key: value for key, value in payload.items() if key != "dataset"}
    metadata.setdefault("dataset_file", dataset_path.name)
    metadata.setdefault("schema_version", metadata.get("schema_version") or "dataset_schema_unspecified")
    return metadata


def build_dataset_metadata_lines(dataset_metadata: Dict[str, Any]) -> List[str]:
    if not dataset_metadata:
        return []

    lines = []
    if dataset_metadata.get("dataset_name"):
        lines.append(f"- 数据集名称：`{dataset_metadata['dataset_name']}`")
    if dataset_metadata.get("schema_version"):
        lines.append(f"- 数据集 schema：`{dataset_metadata['schema_version']}`")

    summary_parts = []
    if dataset_metadata.get("collection_method"):
        summary_parts.append(f"collection=`{dataset_metadata['collection_method']}`")
    if dataset_metadata.get("annotation_level"):
        summary_parts.append(f"annotation=`{dataset_metadata['annotation_level']}`")
    if dataset_metadata.get("source_type"):
        summary_parts.append(f"source=`{dataset_metadata['source_type']}`")
    if summary_parts:
        lines.append("- 数据集口径：" + " / ".join(summary_parts))

    review_parts = []
    if dataset_metadata.get("labeler"):
        review_parts.append(f"labeler=`{dataset_metadata['labeler']}`")
    if dataset_metadata.get("reviewer"):
        review_parts.append(f"reviewer=`{dataset_metadata['reviewer']}`")
    if review_parts:
        lines.append("- 标注责任：" + " / ".join(review_parts))

    if dataset_metadata.get("description"):
        lines.append(f"- 数据集说明：{dataset_metadata['description']}")
    return lines


def compute_dataset_version(cases: List[Dict[str, Any]]) -> str:
    normalized = []
    for case in cases:
        normalized.append(
            {
                "case_id": case["case_id"],
                "query": case["query"],
                "relevant_doc_ids": sorted(case.get("relevant_doc_ids", [])),
                "relevant_chunk_ids": sorted(case.get("relevant_chunk_ids", [])),
                "notes": case.get("notes") or "",
            }
        )
    raw = json.dumps(normalized, ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def normalize_doc_title(value: str) -> str:
    text = (value or "").replace("# ", "").strip()
    if not text:
        return ""
    text = Path(text).stem
    text = re.sub(r"^\d{1,3}[-_ ]+[^\-]+[-_ ]+", "", text)
    text = re.sub(r"^\d{1,3}[-_ ]+", "", text)
    return re.sub(r"\s+", "", text)


def build_doc_alias_map(docs: List[Dict[str, Any]]) -> Dict[str, str]:
    alias_map: Dict[str, str] = {}
    for doc in docs:
        candidates = {
            (doc.get("title") or "").strip(),
            (doc.get("original_file_name") or "").strip(),
            normalize_doc_title(doc.get("title") or ""),
            normalize_doc_title(doc.get("original_file_name") or ""),
        }
        for candidate in list(candidates):
            stem = Path(candidate).stem if candidate else ""
            normalized_stem = normalize_doc_title(stem)
            if stem:
                candidates.add(stem)
            if normalized_stem:
                candidates.add(normalized_stem)
        for candidate in candidates:
            candidate = candidate.strip()
            if not candidate:
                continue
            alias_map[candidate] = doc["doc_id"]
            for token in candidate.replace("（", "_").replace("）", "_").replace("-", "_").split("_"):
                token = token.strip()
                if len(token) > 1:
                    alias_map[token] = doc["doc_id"]
    return alias_map


def resolve_relevant_doc_ids(cases: List[Dict[str, Any]], docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    alias_map = build_doc_alias_map(docs)
    resolved_cases: List[Dict[str, Any]] = []
    for case in cases:
        matched_ids = []
        for keyword in case.get("relevant_doc_ids", []):
            normalized_keyword = normalize_doc_title(keyword)
            for alias, doc_id in alias_map.items():
                normalized_alias = normalize_doc_title(alias)
                if any(
                    candidate
                    and (
                        candidate == normalized_keyword
                        or normalized_keyword in candidate
                        or candidate in normalized_keyword
                    )
                    for candidate in {alias, normalized_alias}
                ):
                    matched_ids.append(doc_id)
        resolved_cases.append(
            {
                "case_id": case["case_id"],
                "query": case["query"],
                "relevant_doc_ids": sorted(set(matched_ids)),
                "relevant_chunk_ids": list(case.get("relevant_chunk_ids", [])),
                "notes": case.get("notes"),
                "doc_aliases": list(case.get("relevant_doc_ids", [])),
            }
        )
    return resolved_cases


def compute_corpus_version_from_docs(docs: List[Dict[str, Any]]) -> str:
    parts = []
    for doc in docs:
        if doc.get("parse_status") != "indexed":
            continue
        source_fingerprint = doc.get("source_fingerprint") or f"legacy:{doc.get('doc_id')}"
        strategy_version = doc.get("chunk_strategy_version") or "unknown"
        parts.append(f"{source_fingerprint}:{strategy_version}")
    raw = "|".join(sorted(parts)) or "empty_corpus"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def aggregate_group_metrics(run_payloads: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    groups = ("bm25_only", "vector_only", "hybrid_no_rerank", "hybrid_rerank")
    core_metrics = ("recall@5", "hit@5", "mrr", "top1_hit")
    aggregated: Dict[str, Dict[str, Any]] = {}
    for group_name in groups:
        group_result: Dict[str, Any] = {}
        for metric_name in core_metrics:
            values = [
                float((run_payload.get("metrics", {}).get("groups", {}).get(group_name, {}) or {}).get(metric_name, 0.0))
                for run_payload in run_payloads
            ]
            group_result[metric_name] = _summarize_required_metric(values)

        exact_chunk_values = [
            (run_payload.get("metrics", {}).get("groups", {}).get(group_name, {}) or {}).get("exact_chunk_hit@5")
            for run_payload in run_payloads
        ]
        exact_chunk_top1_values = [
            (run_payload.get("metrics", {}).get("groups", {}).get(group_name, {}) or {}).get("exact_chunk_top1_hit")
            for run_payload in run_payloads
        ]
        exact_chunk_labeled_cases = [
            int((run_payload.get("metrics", {}).get("groups", {}).get(group_name, {}) or {}).get("exact_chunk_labeled_cases", 0))
            for run_payload in run_payloads
        ]
        group_result["exact_chunk_hit@5"] = _summarize_optional_metric(exact_chunk_values)
        group_result["exact_chunk_top1_hit"] = _summarize_optional_metric(exact_chunk_top1_values)
        group_result["exact_chunk_labeled_cases"] = {
            "mean": round(sum(exact_chunk_labeled_cases) / max(1, len(exact_chunk_labeled_cases)), 2),
            "min": min(exact_chunk_labeled_cases) if exact_chunk_labeled_cases else 0,
            "max": max(exact_chunk_labeled_cases) if exact_chunk_labeled_cases else 0,
            "values": exact_chunk_labeled_cases,
        }
        aggregated[group_name] = group_result
    return aggregated


def build_repeated_runs_markdown(
    *,
    title: str,
    kb_name: str,
    kb_id: str,
    dataset_size: int,
    dataset_version: str,
    dataset_metadata: Dict[str, Any],
    corpus_version: str,
    chunk_strategy_version: str,
    repeat: int,
    runtime_profile_label: str | None,
    runtime_embedding: str | None,
    runtime_rerank: str | None,
    embedding_runtime: Dict[str, Any] | None,
    rerank_runtime: Dict[str, Any] | None,
    aggregated_metrics: Dict[str, Dict[str, Any]],
    run_ids: List[str],
) -> str:
    best_group = None
    best_recall = None
    for group_name, metrics in aggregated_metrics.items():
        current = float((metrics.get("recall@5") or {}).get("mean", 0.0))
        if best_recall is None or current > best_recall:
            best_group = group_name
            best_recall = current

    lines = [
        f"# {title}",
        "",
        f"- schema_version：`{RETRIEVAL_REPORT_SCHEMA_VERSION}`",
        f"- 知识库：`{kb_name}` / `{kb_id}`",
        f"- 样本数：{dataset_size}",
        f"- 重复次数：{repeat}",
        f"- dataset_version：`{dataset_version}`",
        f"- corpus_version：`{corpus_version}`",
        f"- chunk_strategy_version：`{chunk_strategy_version}`",
        f"- 运行归档：{', '.join(f'`{run_id}`' for run_id in run_ids)}",
    ]
    lines.extend(build_dataset_metadata_lines(dataset_metadata))
    if runtime_profile_label:
        lines.append(
            f"- 运行模式：`{runtime_profile_label}` / embedding=`{runtime_embedding or 'unknown'}` / rerank=`{runtime_rerank or 'unknown'}`"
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
            "## 组间均值对比",
            "| Group | Recall@5 mean±std | Hit@5 mean±std | Top1 mean±std | MRR mean±std | ExactChunk@5 |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for group_name in ("bm25_only", "vector_only", "hybrid_no_rerank", "hybrid_rerank"):
        group_metrics = aggregated_metrics.get(group_name, {})
        recall = group_metrics.get("recall@5", {})
        hit = group_metrics.get("hit@5", {})
        top1 = group_metrics.get("top1_hit", {})
        mrr = group_metrics.get("mrr", {})
        exact_chunk = group_metrics.get("exact_chunk_hit@5", {})
        labeled_cases = int((group_metrics.get("exact_chunk_labeled_cases", {}) or {}).get("max", 0))
        lines.append(
            f"| {group_name} | {recall.get('mean', 0):.4f} ± {recall.get('std', 0):.4f} | "
            f"{hit.get('mean', 0):.4f} ± {hit.get('std', 0):.4f} | "
            f"{top1.get('mean', 0):.4f} ± {top1.get('std', 0):.4f} | "
            f"{mrr.get('mean', 0):.4f} ± {mrr.get('std', 0):.4f} | "
            f"{_format_optional_summary(exact_chunk, labeled_cases)} |"
        )
    lines.extend(
        [
            "",
            "## 结论口径",
            f"- 当前重复实验下 Recall@5 均值最高的组别：`{best_group}`",
            "- 论文或答辩应优先引用均值和失败样例，不应只引用单次最好结果。",
            "- 若 `bm25_only` 仍优于混合链路，应如实说明复杂链路尚未稳定超过强关键词基线。",
        ]
    )
    if _has_zero_std_for_all_repeats(aggregated_metrics):
        lines.extend(
            [
                "",
                "## 重复说明",
                "- 当前重复运行的标准差为 0，说明该配置下 pipeline 基本是确定性的。",
                "- 这只能说明“同配置重复一致”，不等于统计意义上的稳健泛化；论文和答辩应明确说明这一点。",
            ]
        )
    return "\n".join(lines).strip() + "\n"


def write_run_artifacts(
    run_payload: Dict[str, Any],
    output_root: Path,
    *,
    latest_markdown_path: Path | None = None,
) -> Path:
    run_id = run_payload["run_id"]
    target_dir = output_root / run_id
    target_dir.mkdir(parents=True, exist_ok=True)

    run_json_path = target_dir / "run.json"
    cases_csv_path = target_dir / "cases.csv"
    report_md_path = target_dir / "report.md"

    run_json_path.write_text(json.dumps(run_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_cases_csv(run_payload, cases_csv_path)
    report_text = _build_report_markdown(run_payload)
    report_md_path.write_text(report_text, encoding="utf-8")
    if latest_markdown_path is not None:
        latest_markdown_path.parent.mkdir(parents=True, exist_ok=True)
        latest_markdown_path.write_text(report_text, encoding="utf-8")
    return target_dir


def _write_cases_csv(run_payload: Dict[str, Any], csv_path: Path) -> None:
    metrics = run_payload.get("metrics", {})
    cases = metrics.get("cases", [])
    fieldnames = [
        "run_id",
        "case_id",
        "query",
        "group",
        "rank",
        "chunk_id",
        "doc_id",
        "article_no",
        "section",
        "matched_relevant_chunk",
        "matched_relevant_doc",
        "recall@5",
        "hit@5",
        "top1_hit",
        "mrr",
        "first_hit_rank",
        "exact_chunk_labeled",
        "exact_chunk_hit@5",
        "exact_chunk_top1_hit",
        "exact_chunk_first_hit_rank",
        "bm25",
        "vector",
        "rrf",
        "rerank",
        "snippet",
    ]
    with csv_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for case in cases:
            groups = case.get("groups", {})
            for group_name, group_data in groups.items():
                entries = group_data.get("entries", [])
                if not entries:
                    writer.writerow(
                        {
                            "run_id": run_payload["run_id"],
                            "case_id": case.get("case_id"),
                            "query": case.get("query"),
                            "group": group_name,
                            "recall@5": group_data.get("recall@5"),
                            "hit@5": group_data.get("hit@5"),
                            "top1_hit": group_data.get("top1_hit"),
                            "mrr": group_data.get("mrr"),
                            "first_hit_rank": group_data.get("first_hit_rank"),
                            "exact_chunk_labeled": group_data.get("exact_chunk_labeled"),
                            "exact_chunk_hit@5": group_data.get("exact_chunk_hit@5"),
                            "exact_chunk_top1_hit": group_data.get("exact_chunk_top1_hit"),
                            "exact_chunk_first_hit_rank": group_data.get("exact_chunk_first_hit_rank"),
                        }
                    )
                    continue
                for entry in entries:
                    writer.writerow(
                        {
                            "run_id": run_payload["run_id"],
                            "case_id": case.get("case_id"),
                            "query": case.get("query"),
                            "group": group_name,
                            "rank": entry.get("rank"),
                            "chunk_id": entry.get("chunk_id"),
                            "doc_id": entry.get("doc_id"),
                            "article_no": entry.get("article_no"),
                            "section": entry.get("section"),
                            "matched_relevant_chunk": entry.get("matched_relevant_chunk"),
                            "matched_relevant_doc": entry.get("matched_relevant_doc"),
                            "recall@5": group_data.get("recall@5"),
                            "hit@5": group_data.get("hit@5"),
                            "top1_hit": group_data.get("top1_hit"),
                            "mrr": group_data.get("mrr"),
                            "first_hit_rank": group_data.get("first_hit_rank"),
                            "exact_chunk_labeled": group_data.get("exact_chunk_labeled"),
                            "exact_chunk_hit@5": group_data.get("exact_chunk_hit@5"),
                            "exact_chunk_top1_hit": group_data.get("exact_chunk_top1_hit"),
                            "exact_chunk_first_hit_rank": group_data.get("exact_chunk_first_hit_rank"),
                            "bm25": entry.get("scores", {}).get("bm25"),
                            "vector": entry.get("scores", {}).get("vector"),
                            "rrf": entry.get("scores", {}).get("rrf"),
                            "rerank": entry.get("scores", {}).get("rerank"),
                            "snippet": entry.get("snippet"),
                        }
                    )


def _build_report_markdown(run_payload: Dict[str, Any]) -> str:
    config = run_payload.get("config", {})
    metrics = run_payload.get("metrics", {})
    groups = metrics.get("groups", {})
    best_recall_group = _best_group(groups, "recall@5")
    best_mrr_group = _best_group(groups, "mrr")
    hybrid_metrics = groups.get("hybrid_rerank", {})
    vector_metrics = groups.get("vector_only", {})
    bm25_metrics = groups.get("bm25_only", {})
    hybrid_vs_vector_recall = _metric_delta(hybrid_metrics, vector_metrics, "recall@5")
    hybrid_vs_vector_mrr = _metric_delta(hybrid_metrics, vector_metrics, "mrr")
    hybrid_vs_bm25_recall = _metric_delta(hybrid_metrics, bm25_metrics, "recall@5")
    hybrid_vs_bm25_mrr = _metric_delta(hybrid_metrics, bm25_metrics, "mrr")
    runtime_profile = config.get("runtime_profile") or {}
    lines = [
        "# 实验结果报告",
        f"**实验 ID**: `{run_payload['run_id']}`",
        f"**模式**: `{run_payload.get('mode', 'unknown')}`",
        f"**运行时间**: `{run_payload.get('created_at', '')}`",
        "",
        "## 版本信息",
        f"- schema_version: `{run_payload.get('schema_version') or config.get('evaluation_schema_version') or RETRIEVAL_REPORT_SCHEMA_VERSION}`",
        f"- dataset_version: `{config.get('dataset_version', '')}`",
        f"- corpus_version: `{config.get('corpus_version', '')}`",
        f"- chunk_strategy_version: `{config.get('chunk_strategy_version', '')}`",
        f"- vector_backend: `{config.get('vector_backend', '')}`",
        f"- runtime_profile: `{runtime_profile.get('label', 'unknown')}` / `{runtime_profile.get('name', 'unknown')}`",
        f"- embedding(实际): `{config.get('embedding_provider', '')}` / `{config.get('embedding_model', '')}`",
        f"- embedding(配置): `{config.get('embedding_configured_provider', '')}` / `{config.get('embedding_configured_model', '')}`",
        f"- embedding fallback: `{config.get('embedding_fallback_active', False)}` / `{config.get('embedding_fallback_reason') or 'none'}`",
        f"- rerank(实际): `{config.get('rerank_provider', '')}` / `{config.get('rerank_model', '')}`",
        f"- rerank(配置): `{config.get('rerank_configured_provider', '')}` / `{config.get('rerank_configured_model', '')}`",
        f"- rerank fallback: `{config.get('rerank_fallback_active', False)}` / `{config.get('rerank_fallback_reason') or 'none'}`",
        "",
        "## 结论摘要",
        f"- 最佳 Recall@5 组别：`{best_recall_group}` = {groups.get(best_recall_group, {}).get('recall@5', 0) if best_recall_group else 0}",
        f"- 最佳 MRR 组别：`{best_mrr_group}` = {groups.get(best_mrr_group, {}).get('mrr', 0) if best_mrr_group else 0}",
        f"- hybrid_rerank 相比 vector_only：Recall@5 {hybrid_vs_vector_recall}，MRR {hybrid_vs_vector_mrr}",
        f"- hybrid_rerank 相比 bm25_only：Recall@5 {hybrid_vs_bm25_recall}，MRR {hybrid_vs_bm25_mrr}",
        "- 说明：若 bm25_only 优于 hybrid_rerank，说明当前复杂链路未稳定超过强关键词基线，答辩时必须如实说明。",
        "",
        "## 组间指标对比",
        "| Group | Recall@5 | Hit@5 | Top1 | MRR | ExactChunk@5 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for group_name in ("bm25_only", "vector_only", "hybrid_no_rerank", "hybrid_rerank"):
        group = groups.get(group_name, {})
        exact_chunk_text = _format_optional_value(group.get("exact_chunk_hit@5"), int(group.get("exact_chunk_labeled_cases", 0)))
        lines.append(
            f"| {group_name} | {group.get('recall@5', 0)} | {group.get('hit@5', 0)} | "
            f"{group.get('top1_hit', 0)} | {group.get('mrr', 0)} | {exact_chunk_text} |"
        )

    lines.extend(
        [
            "",
            "## 兼容视图",
            "- 以下 baseline / improved 仅为兼容旧版报告字段，不代表它们一定是本次最优/最差组合。",
            f"- baseline(vector_only): Recall@5={metrics.get('baseline', {}).get('recall@5', 0)}, MRR={metrics.get('baseline', {}).get('mrr', 0)}",
            f"- improved(hybrid_rerank): Recall@5={metrics.get('improved', {}).get('recall@5', 0)}, MRR={metrics.get('improved', {}).get('mrr', 0)}",
            "",
            "## 样例明细",
        ]
    )
    for case in metrics.get("cases", [])[:8]:
        lines.append(f"### {case.get('case_id')} - {case.get('query')}")
        for group_name in ("bm25_only", "vector_only", "hybrid_no_rerank", "hybrid_rerank"):
            group = case.get("groups", {}).get(group_name, {})
            lines.append(
                f"- {group_name}: Recall@5={group.get('recall@5', 0)}, Hit@5={group.get('hit@5', 0)}, "
                f"Top1={group.get('top1_hit', 0)}, MRR={group.get('mrr', 0)}, "
                f"first_hit_rank={group.get('first_hit_rank')}, exact_chunk_hit@5={group.get('exact_chunk_hit@5')}"
            )
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def _best_group(groups: Dict[str, Dict[str, Any]], metric_name: str) -> str | None:
    best_name = None
    best_value = None
    for group_name, values in groups.items():
        metric_value = float(values.get(metric_name, 0.0))
        if best_value is None or metric_value > best_value:
            best_name = group_name
            best_value = metric_value
    return best_name


def _metric_delta(current: Dict[str, Any], baseline: Dict[str, Any], metric_name: str) -> str:
    delta = float(current.get(metric_name, 0.0)) - float(baseline.get(metric_name, 0.0))
    return f"{delta:+.4f}"


def _summarize_required_metric(values: List[float]) -> Dict[str, Any]:
    mean = sum(values) / max(1, len(values))
    variance = sum((value - mean) ** 2 for value in values) / max(1, len(values))
    return {
        "mean": round(mean, 4),
        "std": round(math.sqrt(variance), 4),
        "min": round(min(values), 4) if values else 0.0,
        "max": round(max(values), 4) if values else 0.0,
        "values": [round(value, 4) for value in values],
    }


def _summarize_optional_metric(values: List[Any]) -> Dict[str, Any]:
    normalized = [float(value) for value in values if value is not None]
    if not normalized:
        return {"mean": None, "std": None, "min": None, "max": None, "values": [], "count": 0}
    mean = sum(normalized) / len(normalized)
    variance = sum((value - mean) ** 2 for value in normalized) / len(normalized)
    return {
        "mean": round(mean, 4),
        "std": round(math.sqrt(variance), 4),
        "min": round(min(normalized), 4),
        "max": round(max(normalized), 4),
        "values": [round(value, 4) for value in normalized],
        "count": len(normalized),
    }


def _format_optional_summary(summary: Dict[str, Any], labeled_cases: int) -> str:
    if summary.get("mean") is None:
        return f"n/a ({labeled_cases} cases)"
    return f"{summary.get('mean', 0):.4f} ± {summary.get('std', 0):.4f}"


def _format_optional_value(value: Any, labeled_cases: int) -> str:
    if value is None:
        return f"n/a ({labeled_cases} cases)"
    return f"{float(value):.4f}"


def _has_zero_std_for_all_repeats(aggregated_metrics: Dict[str, Dict[str, Any]]) -> bool:
    core_metrics = ("recall@5", "hit@5", "mrr", "top1_hit")
    for group_metrics in aggregated_metrics.values():
        for metric_name in core_metrics:
            std = (group_metrics.get(metric_name) or {}).get("std")
            if std is None or float(std) != 0.0:
                return False
    return True

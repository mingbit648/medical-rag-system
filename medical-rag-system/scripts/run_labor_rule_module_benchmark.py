from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from experiment_utils import load_dataset_metadata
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

from app.core.labor_workflow import build_labor_workflow_payload


RULE_BENCHMARK_SCHEMA_VERSION = "labor_rule_eval_v2"
DEFAULT_REPORT_PATH = REPO_ROOT / "docs" / "labor-rule-module-benchmark.md"
DEFAULT_JSON_PATH = REPO_ROOT / "docs" / "labor-rule-module-benchmark.json"


def evaluate_rule_module(cases: list[dict[str, Any]]) -> tuple[dict[str, float], list[dict[str, Any]]]:
    details: list[dict[str, Any]] = []
    for case in cases:
        payload = build_labor_workflow_payload(
            query=case["query"],
            case_profile=case.get("profile"),
            intent=case.get("intent", "legal_query"),
            response_mode=case.get("response_mode", "legal_without_evidence"),
            evidence_count=case.get("evidence_count", 0),
        )
        expected_issue_labels = issue_codes_to_labels(case.get("expected_issue_codes", []))
        actual_issue_labels = normalize_issue_labels(payload.get("identified_issues"))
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
        }
        details.append(detail)
    metrics = {
        "workflow_stage_accuracy": summarize_boolean_accuracy(details, "workflow_match"),
        "issue_extraction_accuracy": summarize_boolean_accuracy(details, "issue_match"),
        "compensation_eligibility_accuracy": summarize_boolean_accuracy(details, "compensation_match"),
    }
    return metrics, details


def render_markdown(
    *,
    dataset_size: int,
    dataset_version: str,
    dataset_metadata: dict[str, Any],
    metrics: dict[str, float],
    details: list[dict[str, Any]],
) -> str:
    failures = build_failure_examples(details, "workflow_match", "issue_match", "compensation_match")
    lines = [
        "# 劳动争议规则模块评测报告",
        "",
        f"- schema_version：`{RULE_BENCHMARK_SCHEMA_VERSION}`",
        f"- 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- 样本数：{dataset_size}",
        f"- dataset_version：`{dataset_version}`",
        "- 评测对象：`build_labor_workflow_payload(...)` 规则模块",
        "- 口径说明：本报告只验证工作流阶段、争议识别和赔偿测算前提判断，不代表系统端到端聊天效果。",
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
    lines.extend(
        [
            "",
            "## 指标总览",
            f"- workflow stage accuracy：{metrics['workflow_stage_accuracy']:.4f}",
            f"- issue extraction accuracy：{metrics['issue_extraction_accuracy']:.4f}",
            f"- compensation eligibility accuracy：{metrics['compensation_eligibility_accuracy']:.4f}",
            "",
            "## 使用说明",
            "- 本报告可用于说明规则工作流模块的稳定性。",
            "- 论文或答辩若要论证整套系统效果，应配合 `labor-system-evaluation` 报告一起引用。",
            "",
            "## 失败样例",
        ]
    )
    if not failures:
        lines.append("- 无")
    else:
        for item in failures[:12]:
            lines.append(
                f"- {item['case_id']}：stage={item['actual_stage']} (expected {item['expected_stage']}), "
                f"issues={item['actual_issue_labels']} (expected {item['expected_issue_labels']}), "
                f"can_estimate={item['actual_can_estimate_compensation']} "
                f"(expected {item['expected_can_estimate_compensation']})"
            )
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="运行劳动争议规则模块评测")
    parser.add_argument("--dataset", default=str(DEFAULT_DATASET_PATH), help="评测数据集路径")
    parser.add_argument("--report-path", default=str(DEFAULT_REPORT_PATH), help="Markdown 报告输出路径")
    parser.add_argument("--json-path", default=str(DEFAULT_JSON_PATH), help="JSON 结果输出路径")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cases = load_labor_cases(Path(args.dataset))
    dataset_metadata = load_dataset_metadata(Path(args.dataset))
    metrics, details = evaluate_rule_module(cases)
    dataset_version = compute_labor_dataset_version(cases)
    markdown = render_markdown(
        dataset_size=len(cases),
        dataset_version=dataset_version,
        dataset_metadata=dataset_metadata,
        metrics=metrics,
        details=details,
    )
    Path(args.report_path).write_text(markdown, encoding="utf-8")
    Path(args.json_path).write_text(
        json.dumps(
            {
                "schema_version": RULE_BENCHMARK_SCHEMA_VERSION,
                "dataset_size": len(cases),
                "dataset_version": dataset_version,
                "dataset_metadata": dataset_metadata,
                "corpus_version": None,
                "chunk_strategy_version": None,
                "runtime_profile": {
                    "name": "rule-offline",
                    "label": "离线规则",
                },
                "embedding_runtime": None,
                "rerank_runtime": None,
                "metrics": metrics,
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

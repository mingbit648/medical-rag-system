from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUTS = [
    REPO_ROOT / "docs" / "labor-system-evaluation.json",
    REPO_ROOT / "docs" / "paper-labor-system-evaluation.json",
]
DEFAULT_MD_PATH = REPO_ROOT / "docs" / "citation-audit-sheet.md"
DEFAULT_CSV_PATH = REPO_ROOT / "docs" / "citation-audit-sheet.csv"
MANUAL_FIELDS = (
    "doc_hit_manual",
    "citation_correct_manual",
    "overclaim_manual",
    "misleading_risk_manual",
    "review_notes",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="从系统评测 JSON 生成 citation 人工抽检表")
    parser.add_argument("--inputs", nargs="+", default=[str(path) for path in DEFAULT_INPUTS], help="系统评测 JSON 路径列表")
    parser.add_argument("--limit", type=int, default=20, help="抽检题目数量")
    parser.add_argument("--md-path", default=str(DEFAULT_MD_PATH), help="Markdown 输出路径")
    parser.add_argument("--csv-path", default=str(DEFAULT_CSV_PATH), help="CSV 输出路径")
    return parser.parse_args()


def load_reports(paths: list[Path]) -> list[dict[str, Any]]:
    reports = []
    for path in paths:
        if not path.exists():
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["_source_path"] = str(path.relative_to(REPO_ROOT))
        reports.append(payload)
    return reports


def _push_unique(rows: list[dict[str, Any]], seen: set[tuple[str, str]], detail: dict[str, Any], source_path: str, source_schema: str, source_dataset_version: str) -> None:
    key = (source_path, str(detail.get("case_id")))
    if key in seen:
        return
    seen.add(key)
    rows.append(
        {
            "source_report": source_path,
            "source_schema_version": source_schema,
            "source_dataset_version": source_dataset_version,
            "case_id": detail.get("case_id"),
            "query": detail.get("query"),
            "expected_stage": detail.get("expected_stage"),
            "actual_stage": detail.get("actual_stage"),
            "citation_precision@3": detail.get("citation_precision@3"),
            "citation_top1_hit": detail.get("top1_citation_hit"),
            "top3_citation_doc_ids": detail.get("top3_citation_doc_ids", []),
            "relevant_doc_ids": detail.get("relevant_doc_ids", []),
            "doc_hit_manual": "",
            "citation_correct_manual": "",
            "overclaim_manual": "",
            "misleading_risk_manual": "",
            "review_notes": "",
        }
    )


def resolve_schema_version(report: dict[str, Any]) -> str:
    schema = str(report.get("schema_version") or "").strip()
    if schema:
        return schema
    source_path = str(report.get("_source_path") or "")
    if "system-evaluation" in source_path:
        return "labor_system_eval_legacy"
    if "rule-module" in source_path:
        return "labor_rule_eval_legacy"
    return "legacy_snapshot"


def build_audit_rows(reports: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    for report in reports:
        details = report.get("details", [])
        detail_map = {item.get("case_id"): item for item in details}
        for queued in report.get("manual_review_queue", []):
            case_id = queued.get("case_id")
            if case_id in detail_map:
                _push_unique(
                    rows,
                    seen,
                    detail_map[case_id],
                    report["_source_path"],
                    resolve_schema_version(report),
                    report.get("dataset_version", "unknown"),
                )
                if len(rows) >= limit:
                    return rows

    for report in reports:
        details = sorted(
            report.get("details", []),
            key=lambda item: (
                float(item.get("citation_precision@3") or 0.0),
                0 if item.get("top1_citation_hit") else 1,
                str(item.get("case_id") or ""),
            ),
        )
        for detail in details:
            _push_unique(
                rows,
                seen,
                detail,
                report["_source_path"],
                resolve_schema_version(report),
                report.get("dataset_version", "unknown"),
            )
            if len(rows) >= limit:
                return rows

    return rows[:limit]


def load_existing_annotations(path: Path) -> dict[tuple[str, str], dict[str, str]]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        annotations: dict[tuple[str, str], dict[str, str]] = {}
        for row in reader:
            key = (str(row.get("source_report") or ""), str(row.get("case_id") or ""))
            if not key[0] or not key[1]:
                continue
            annotations[key] = {field: str(row.get(field) or "") for field in MANUAL_FIELDS}
        return annotations


def merge_existing_annotations(rows: list[dict[str, Any]], existing_annotations: dict[tuple[str, str], dict[str, str]]) -> None:
    for row in rows:
        key = (str(row.get("source_report") or ""), str(row.get("case_id") or ""))
        existing = existing_annotations.get(key)
        if not existing:
            continue
        for field in MANUAL_FIELDS:
            if existing.get(field):
                row[field] = existing[field]


def render_markdown(rows: list[dict[str, Any]], reports: list[dict[str, Any]]) -> str:
    completed = sum(
        1
        for row in rows
        if row.get("doc_hit_manual")
        and row.get("citation_correct_manual")
        and row.get("overclaim_manual")
        and row.get("misleading_risk_manual")
    )
    lines = [
        "# Citation 人工抽检表",
        "",
        f"- 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- 抽检题数：{len(rows)}",
        f"- 人工回填状态：{completed}/{len(rows)} 已完成首轮回填。",
        "- 使用方式：人工逐题核对引用文档、摘要片段和回答结论；完成后同步回填 CSV。",
        "- 手工字段建议：`doc_hit_manual=yes/no`、`citation_correct_manual=yes/no`、`overclaim_manual=yes/no`、`misleading_risk_manual=low/medium/high`。",
        "",
        "## 来源报告",
    ]
    for report in reports:
        sampled = report.get("sampled_from_size")
        sample_note = f" / sampled={report.get('dataset_size')}/{sampled}" if sampled else f" / sampled={report.get('dataset_size')}"
        lines.append(
            f"- `{report['_source_path']}` / schema=`{resolve_schema_version(report)}` / "
            f"dataset_version=`{report.get('dataset_version', 'unknown')}`{sample_note}"
        )

    lines.extend(
        [
            "",
            "## 抽检表",
            "| Source | Case | Stage | Precision@3 | Top1 | Query | Relevant Docs | Top3 Cited Docs | Manual Fields |",
            "|---|---|---|---:|---|---|---|---|---|",
        ]
    )
    for row in rows:
        manual_summary = (
            f"doc_hit={row.get('doc_hit_manual') or ''} / "
            f"citation_correct={row.get('citation_correct_manual') or ''} / "
            f"overclaim={row.get('overclaim_manual') or ''} / "
            f"risk={row.get('misleading_risk_manual') or ''}"
        )
        lines.append(
            f"| {row['source_report']} | {row['case_id']} | {row['actual_stage']} | "
            f"{row.get('citation_precision@3', 0) or 0:.4f} | {row.get('citation_top1_hit')} | "
            f"{row['query']} | {', '.join(row['relevant_doc_ids'])} | {', '.join(row['top3_citation_doc_ids'])} | {manual_summary} |"
        )
    return "\n".join(lines) + "\n"


def write_csv(rows: list[dict[str, Any]], path: Path) -> None:
    fieldnames = [
        "source_report",
        "source_schema_version",
        "source_dataset_version",
        "case_id",
        "query",
        "expected_stage",
        "actual_stage",
        "citation_precision@3",
        "citation_top1_hit",
        "top3_citation_doc_ids",
        "relevant_doc_ids",
        "doc_hit_manual",
        "citation_correct_manual",
        "overclaim_manual",
        "misleading_risk_manual",
        "review_notes",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    **row,
                    "top3_citation_doc_ids": "|".join(row.get("top3_citation_doc_ids", [])),
                    "relevant_doc_ids": "|".join(row.get("relevant_doc_ids", [])),
                }
            )


def main() -> None:
    args = parse_args()
    input_paths = [Path(item) for item in args.inputs]
    reports = load_reports(input_paths)
    if not reports:
        raise SystemExit("未找到可用的系统评测 JSON 报告")

    rows = build_audit_rows(reports, args.limit)
    md_path = Path(args.md_path)
    csv_path = Path(args.csv_path)
    existing_annotations = load_existing_annotations(csv_path)
    merge_existing_annotations(rows, existing_annotations)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_markdown(rows, reports), encoding="utf-8")
    write_csv(rows, csv_path)
    print(f"Markdown 抽检表: {md_path}")
    print(f"CSV 抽检表: {csv_path}")


if __name__ == "__main__":
    main()

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from admin_credentials import resolve_admin_credentials
from api_helpers import DEFAULT_ADMIN_EMAIL, DEFAULT_API_BASE
from labor_eval_utils import DEFAULT_DATASET_PATH, REPO_ROOT
from run_labor_rule_module_benchmark import (
    DEFAULT_JSON_PATH as RULE_JSON_PATH,
    DEFAULT_REPORT_PATH as RULE_REPORT_PATH,
    evaluate_rule_module,
    render_markdown as render_rule_module_markdown,
)
from run_labor_system_evaluation import (
    DEFAULT_JSON_PATH as SYSTEM_JSON_PATH,
    DEFAULT_REPORT_PATH as SYSTEM_REPORT_PATH,
    SYSTEM_EVAL_SCHEMA_VERSION,
    evaluate_system,
    render_markdown as render_system_markdown,
)
from labor_eval_utils import compute_labor_dataset_version, load_labor_cases


DEFAULT_REPORT_PATH = REPO_ROOT / "docs" / "labor-special-benchmark.md"
DEFAULT_JSON_PATH = REPO_ROOT / "docs" / "labor-special-benchmark.json"


def render_markdown(
    *,
    dataset_version: str,
    dataset_size: int,
    rule_metrics: dict[str, float],
    system_metrics: dict[str, float] | None,
    system_error: str | None,
) -> str:
    lines = [
        "# 劳动争议专项评测兼容入口说明",
        "",
        f"- 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- 样本数：{dataset_size}",
        f"- dataset_version：`{dataset_version}`",
        "- 当前仓库已把“专项评测”拆成两份正式报告，避免规则模块和系统端到端指标混写。",
        "",
        "## 正式引用路径",
        "- 规则模块评测：`docs/labor-rule-module-benchmark.md`",
        "- 系统端到端评测：`docs/labor-system-evaluation.md`",
        "",
        "## 当前摘要",
        f"- 规则模块 workflow stage accuracy：{rule_metrics['workflow_stage_accuracy']:.4f}",
        f"- 规则模块 issue extraction accuracy：{rule_metrics['issue_extraction_accuracy']:.4f}",
        f"- 规则模块 compensation eligibility accuracy：{rule_metrics['compensation_eligibility_accuracy']:.4f}",
    ]
    if system_metrics is None:
        lines.extend(
            [
                "- 系统端到端评测：本次未执行",
                f"- 原因：{system_error or '未提供管理员凭据或运行环境不可用'}",
            ]
        )
    else:
        lines.extend(
            [
                f"- 系统端到端 workflow stage accuracy：{system_metrics['workflow_stage_accuracy']:.4f}",
                f"- 系统端到端 issue extraction accuracy：{system_metrics['issue_extraction_accuracy']:.4f}",
                f"- 系统端到端 citation hit rate：{system_metrics['citation_hit_rate']:.4f}",
                f"- 系统端到端 citation precision@3：{system_metrics['citation_precision@3']:.4f}",
                f"- 系统端到端 empty recall rate：{system_metrics['empty_recall_rate']:.4f}",
            ]
        )
    lines.extend(
        [
            "",
            "## 说明",
            "- `run_labor_special_benchmark.py` 仅保留为兼容命令入口。",
            "- 论文或答辩请分别引用模块报告和系统报告，不再直接引用本兼容摘要。",
        ]
    )
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="兼容入口：同时生成劳动争议规则模块评测与系统端到端评测摘要")
    parser.add_argument("--dataset", default=str(DEFAULT_DATASET_PATH), help="评测数据集路径")
    parser.add_argument("--report-path", default=str(DEFAULT_REPORT_PATH), help="兼容 Markdown 摘要输出路径")
    parser.add_argument("--json-path", default=str(DEFAULT_JSON_PATH), help="兼容 JSON 摘要输出路径")
    parser.add_argument("--api-base", default=DEFAULT_API_BASE, help="后端 API 地址")
    parser.add_argument("--admin-email", default=DEFAULT_ADMIN_EMAIL, help="管理员邮箱")
    parser.add_argument("--admin-password", default=None, help="管理员密码")
    parser.add_argument("--kb-id", default=None, help="指定评测知识库 ID")
    parser.add_argument("--skip-system", action="store_true", help="跳过系统端到端评测，只生成规则模块摘要")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cases = load_labor_cases(Path(args.dataset))
    dataset_version = compute_labor_dataset_version(cases)

    rule_metrics, rule_details = evaluate_rule_module(cases)
    Path(RULE_REPORT_PATH).write_text(
        render_rule_module_markdown(
            dataset_size=len(cases),
            dataset_version=dataset_version,
            metrics=rule_metrics,
            details=rule_details,
        ),
        encoding="utf-8",
    )
    Path(RULE_JSON_PATH).write_text(
        json.dumps(
            {
                "dataset_size": len(cases),
                "dataset_version": dataset_version,
                "metrics": rule_metrics,
                "details": rule_details,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    system_metrics = None
    system_details = None
    system_kb_meta = None
    system_runtime_meta = None
    manual_review_queue = None
    system_error = None
    if not args.skip_system:
        try:
            admin_email, admin_password = resolve_admin_credentials(
                args.admin_email,
                args.admin_password,
                purpose="劳动争议专项系统评测",
            )
            system_metrics, system_details, system_kb_meta, system_runtime_meta, manual_review_queue = evaluate_system(
                cases=cases,
                api_base=args.api_base,
                email=admin_email,
                password=admin_password,
                kb_id=args.kb_id,
            )
            Path(SYSTEM_REPORT_PATH).write_text(
                render_system_markdown(
                    dataset_size=len(cases),
                    dataset_version=dataset_version,
                    metrics=system_metrics,
                    details=system_details,
                    kb_meta=system_kb_meta,
                    runtime_meta=system_runtime_meta,
                    manual_review_queue=manual_review_queue,
                ),
                encoding="utf-8",
            )
            Path(SYSTEM_JSON_PATH).write_text(
                json.dumps(
                    {
                        "schema_version": SYSTEM_EVAL_SCHEMA_VERSION,
                        "dataset_size": len(cases),
                        "dataset_version": dataset_version,
                        "metrics": system_metrics,
                        "kb_meta": system_kb_meta,
                        "runtime_meta": system_runtime_meta,
                        "manual_review_queue": manual_review_queue,
                        "details": system_details,
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
        except Exception as exc:
            system_error = str(exc)

    markdown = render_markdown(
        dataset_version=dataset_version,
        dataset_size=len(cases),
        rule_metrics=rule_metrics,
        system_metrics=system_metrics,
        system_error=system_error,
    )
    Path(args.report_path).write_text(markdown, encoding="utf-8")
    Path(args.json_path).write_text(
        json.dumps(
            {
                "deprecated": True,
                "dataset_version": dataset_version,
                "dataset_size": len(cases),
                "rule_module_metrics": rule_metrics,
                "system_metrics": system_metrics,
                "system_error": system_error,
                "canonical_reports": {
                    "rule_module": "docs/labor-rule-module-benchmark.md",
                    "system": "docs/labor-system-evaluation.md",
                },
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(markdown)


if __name__ == "__main__":
    main()

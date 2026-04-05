from __future__ import annotations

import argparse
import json
import os
import re
import sys
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import httpx

from admin_credentials import resolve_admin_credentials


REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = REPO_ROOT / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.labor_workflow import build_labor_workflow_payload


STAGE_LABELS = {
    "intake": "案情接收",
    "clarify": "补充信息",
    "issue_identification": "争议识别",
    "compensation_estimate": "赔偿测算",
    "evidence_checklist": "证据梳理",
    "action_plan": "维权路径",
    "summary": "咨询纪要",
}

FIELD_LABELS = {
    "matter_type": "纠纷类型",
    "incident_time": "发生时间",
    "incident_region": "发生地区",
    "claim_goal": "核心诉求",
    "labor.employment_start_date": "入职时间",
    "labor.termination_date": "解除/离职时间",
    "labor.avg_month_salary": "月平均工资",
    "labor.wage_arrears_amount_or_months": "欠薪金额/月份",
}

DEFAULT_API_BASE = os.getenv("LEGAL_RAG_API_BASE", "http://127.0.0.1:8001")
DEFAULT_ADMIN_EMAIL = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "admin@example.com")
PREFERRED_KB_NAMES = ("劳动争议演示库-v2", "劳动争议演示库")
DEMO_DOC_TITLE_HINTS = (
    "劳动合同法-未签合同与解除摘录",
    "劳动争议调解仲裁法-程序摘录",
    "劳动报酬与解除补偿演示要点",
    "未签合同与辞退补偿审查要点",
    "拖欠工资维权提示",
    "劳动仲裁演示流程清单",
    "劳动仲裁申请书示范模板",
    "劳动关系与欠薪证据清单样本",
    "考勤与解除通知样本",
)


def make_profile(**overrides: Any) -> Dict[str, Any]:
    profile = {
        "matter_type": "labor",
        "incident_time": "2026-01",
        "incident_region": "深圳",
        "user_role": "劳动者",
        "claim_goal": "申请赔偿/补偿",
        "facts_summary": "劳动争议演示案情",
        "labor": {
            "employment_status": "dismissed",
            "contract_status": "signed",
            "salary_status": "normal",
            "dispute_stage": "negotiation",
            "employment_start_date": "2024-03",
            "termination_date": "2026-01-15",
            "avg_month_salary": "8000",
            "termination_reason": "裁员",
            "social_insurance_status": "paid",
            "wage_arrears_status": "none",
            "wage_arrears_amount_or_months": None,
            "overtime_dispute": "no",
        },
        "missing_fields": [],
    }
    next_profile = deepcopy(profile)
    for key, value in overrides.items():
        if key == "labor":
            next_profile["labor"].update(value)
        else:
            next_profile[key] = value
    return next_profile


def build_consultation_memo_filename(now: datetime) -> str:
    return now.strftime("咨询纪要-%Y%m%d-%H%M%S.txt")


def build_consultation_memo_text(
    *,
    case_profile: Dict[str, Any] | None,
    assistant_content: str,
    workflow_payload: Dict[str, Any],
) -> str:
    case_profile = case_profile or {}
    labor = case_profile.get("labor") or {}
    facts = []
    if case_profile.get("incident_region"):
        facts.append(f"地区：{case_profile['incident_region']}")
    if case_profile.get("incident_time"):
        facts.append(f"时间：{case_profile['incident_time']}")
    if case_profile.get("claim_goal"):
        facts.append(f"诉求：{case_profile['claim_goal']}")
    if case_profile.get("facts_summary"):
        facts.append(f"案情：{case_profile['facts_summary']}")
    if labor.get("termination_reason"):
        facts.append(f"解除原因：{labor['termination_reason']}")

    issues = workflow_payload.get("identified_issues") or []
    summary = workflow_payload.get("compensation_summary") or {}
    compensation_items = summary.get("items") or []
    evidence_items = workflow_payload.get("evidence_checklist") or []
    action_items = workflow_payload.get("action_plan") or []

    sections = [
        ("案情摘要", "；".join(facts) if facts else (workflow_payload.get("consultation_summary") or "待补充")),
        ("争议焦点", "、".join(issues) if issues else "待补充"),
        ("初步法律判断", assistant_content or "待补充"),
        (
            "赔偿/补偿估算",
            "\n".join(
                f"- {item['title']}：{item.get('formula') or '待补充'}"
                + (f"，预计 {item['amount']} 元" if item.get("amount") is not None else "")
                for item in compensation_items
            )
            if compensation_items
            else "暂不具备明确测算条件",
        ),
        (
            "建议准备的证据",
            "\n".join(f"- {item['title']}：{item['detail']}" for item in evidence_items) if evidence_items else "待补充",
        ),
        (
            "建议的下一步维权路径",
            "\n".join(f"- {item['title']}：{item['detail']}" for item in action_items) if action_items else "待补充",
        ),
    ]
    return "\n\n".join(f"{title}\n{body}" for title, body in sections)


OFFLINE_SCENARIOS = [
    {
        "name": "没签劳动合同被辞退",
        "query": "没签劳动合同被辞退，赔偿怎么算？",
        "intent": "legal_query",
        "response_mode": "legal_with_evidence",
        "evidence_count": 3,
        "profile": make_profile(
            facts_summary="2024年3月入职，2026年1月15日被辞退，始终未签劳动合同。",
            labor={"contract_status": "unsigned"},
        ),
    },
    {
        "name": "公司拖欠工资",
        "query": "公司拖欠工资，我现在怎么办？",
        "intent": "legal_query",
        "response_mode": "legal_with_evidence",
        "evidence_count": 2,
        "profile": make_profile(
            claim_goal="追讨拖欠工资",
            facts_summary="仍在职，公司已拖欠工资，但暂时还没算清具体金额。",
            labor={
                "employment_status": "employed",
                "salary_status": "owed",
                "wage_arrears_status": "owed",
                "wage_arrears_amount_or_months": None,
                "termination_date": None,
                "termination_reason": None,
            },
        ),
    },
    {
        "name": "想申请劳动仲裁",
        "query": "我想申请劳动仲裁，下一步流程怎么走？",
        "intent": "legal_query",
        "response_mode": "legal_with_evidence",
        "evidence_count": 4,
        "profile": make_profile(
            claim_goal="申请劳动仲裁",
            facts_summary="被公司违法辞退，打算进入仲裁程序。",
            labor={"contract_status": "signed", "dispute_stage": "arbitration"},
        ),
    },
    {
        "name": "只有一句“怎么办”",
        "query": "怎么办",
        "intent": "clarify",
        "response_mode": "clarify",
        "evidence_count": 0,
        "profile": {
            "matter_type": None,
            "incident_time": None,
            "incident_region": None,
            "claim_goal": None,
            "facts_summary": None,
            "labor": {},
            "missing_fields": ["matter_type", "incident_time", "incident_region", "claim_goal"],
        },
    },
    {
        "name": "案情已补全后再次追问赔偿",
        "query": "案情我都补全了，再帮我算赔偿。",
        "intent": "legal_query",
        "response_mode": "legal_with_evidence",
        "evidence_count": 3,
        "profile": make_profile(
            claim_goal="测算赔偿与补偿",
            facts_summary="合同已签，但公司辞退并拖欠两个月工资，案情字段已经补齐。",
            labor={
                "contract_status": "signed",
                "salary_status": "owed",
                "avg_month_salary": "12000",
                "wage_arrears_status": "owed",
                "wage_arrears_amount_or_months": "24000",
            },
        ),
    },
]

API_SCENARIOS = [
    {
        "name": "没签劳动合同被辞退",
        "query": "我在深圳于2024年3月入职，2026年1月15日被公司辞退，月工资8000元，公司一直没给我签劳动合同，赔偿怎么算？",
    },
    {
        "name": "公司拖欠工资",
        "query": "公司拖欠工资两个月，我现在怎么办？",
    },
    {
        "name": "想申请劳动仲裁",
        "query": "我想申请劳动仲裁，下一步流程怎么走？",
    },
    {
        "name": "只有一句“怎么办”",
        "query": "怎么办",
    },
    {
        "name": "案情已补全后再次追问赔偿",
        "query": "案情我都补全了，再帮我算赔偿。",
        "case_profile_patch": {
            "matter_type": "labor",
            "incident_time": "2026-01",
            "incident_region": "深圳",
            "user_role": "劳动者",
            "claim_goal": "测算赔偿与补偿",
            "facts_summary": "合同已签，但公司辞退并拖欠两个月工资，案情字段已经补齐。",
            "labor": {
                "employment_status": "dismissed",
                "contract_status": "signed",
                "salary_status": "owed",
                "dispute_stage": "arbitration",
                "employment_start_date": "2024-03",
                "termination_date": "2026-01-15",
                "avg_month_salary": "12000",
                "termination_reason": "裁员",
                "wage_arrears_status": "owed",
                "wage_arrears_amount_or_months": "24000",
            },
        },
    },
]


def field_labels(fields: List[str]) -> List[str]:
    return [FIELD_LABELS.get(field, field) for field in fields]


def render_offline_result(export_name: str, scenario: Dict[str, Any]) -> Dict[str, Any]:
    payload = build_labor_workflow_payload(
        query=scenario["query"],
        case_profile=scenario["profile"],
        intent=scenario["intent"],
        response_mode=scenario["response_mode"],
        evidence_count=scenario["evidence_count"],
    )
    follow_up = field_labels(payload.get("follow_up_fields") or [])
    assistant_content = build_assistant_content(payload, follow_up)
    memo_text = build_consultation_memo_text(
        case_profile=scenario["profile"],
        assistant_content=assistant_content,
        workflow_payload=payload,
    )
    return {
        "name": scenario["name"],
        "query": scenario["query"],
        "workflow": payload,
        "follow_up_labels": follow_up,
        "assistant_content": assistant_content,
        "memo_filename": export_name,
        "memo_preview": " / ".join(memo_text.splitlines()[:6]),
        "citations": [],
    }


def build_assistant_content(payload: Dict[str, Any], follow_up_labels: List[str]) -> str:
    if payload.get("can_estimate_compensation") and payload.get("compensation_summary", {}).get("items"):
        item_titles = "、".join(item["title"] for item in payload["compensation_summary"]["items"])
        return f"建议优先主张 {item_titles}，并结合证据与当地口径核实金额。"
    if follow_up_labels:
        return f"当前信息不足，先补充 {('、'.join(follow_up_labels))}。"
    if payload.get("action_plan"):
        return "建议按维权路径逐步推进，并同步整理证据与时间线。"
    return "先明确争议类型、核心事实和诉求，再继续判断。"


def login(client: httpx.Client, *, email: str, password: str) -> dict[str, Any]:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password}, timeout=20.0)
    response.raise_for_status()
    session_cookie = response.cookies.get("legal_rag_session") or client.cookies.get("legal_rag_session")
    if session_cookie:
        # 显式回传会话 cookie，避免本地 http 场景被 Secure cookie 策略拦掉。
        client.headers["Cookie"] = f"legal_rag_session={session_cookie}"
    return response.json()["data"]


def load_health(client: httpx.Client) -> dict[str, Any]:
    response = client.get("/health", timeout=10.0)
    response.raise_for_status()
    return response.json()


def choose_knowledge_base(client: httpx.Client, preferred_kb_id: str | None = None) -> dict[str, Any]:
    response = client.get("/api/v1/knowledge-bases", timeout=20.0)
    response.raise_for_status()
    items = response.json()["data"]["items"]
    if preferred_kb_id:
        for item in items:
            if item["kb_id"] == preferred_kb_id:
                return item
    for preferred_name in PREFERRED_KB_NAMES:
        for item in items:
            if item["name"] == preferred_name:
                return item
    best_item = None
    best_score = -1
    for item in items:
        docs_response = client.get("/api/v1/docs", params={"kb_id": item["kb_id"]}, timeout=30.0)
        docs_response.raise_for_status()
        titles = [normalize_doc_title(doc.get("title", "")) for doc in docs_response.json()["data"]["items"]]
        score = sum(
            1
            for hint in DEMO_DOC_TITLE_HINTS
            if any(hint == title or hint in title or title in hint for title in titles)
        )
        if score > best_score:
            best_item = item
            best_score = score
    if best_item and best_score > 0:
        return best_item
    if not items:
        raise RuntimeError("当前账号下没有可用知识库")
    return items[0]


def normalize_doc_title(value: str) -> str:
    text = (value or "").replace("# ", "").strip()
    if not text:
        return ""
    text = Path(text).stem
    text = re.sub(r"^\d{1,3}[-_ ]+[^\-]+[-_ ]+", "", text)
    text = re.sub(r"^\d{1,3}[-_ ]+", "", text)
    return re.sub(r"\s+", "", text)


def normalize_demo_kb_name(value: str | None) -> str:
    text = (value or "").strip()
    if text and "?" not in text and "�" not in text:
        return text
    if text.endswith("-v2"):
        return PREFERRED_KB_NAMES[0]
    if text:
        return PREFERRED_KB_NAMES[-1]
    return PREFERRED_KB_NAMES[0]


def create_session(client: httpx.Client, kb_id: str, title: str) -> str:
    response = client.post("/api/v1/chat/sessions", json={"kb_id": kb_id, "title": title}, timeout=20.0)
    response.raise_for_status()
    return response.json()["data"]["session_id"]


def patch_case_profile(client: httpx.Client, session_id: str, patch: Dict[str, Any]) -> None:
    response = client.patch(f"/api/v1/chat/sessions/{session_id}/case-profile", json=patch, timeout=20.0)
    response.raise_for_status()


def send_message(client: httpx.Client, session_id: str, query: str) -> Dict[str, Any]:
    response = client.post(f"/api/v1/chat/sessions/{session_id}/messages", json={"query": query}, timeout=60.0)
    response.raise_for_status()
    return response.json()["data"]


def render_api_results(
    *,
    api_base: str,
    email: str,
    password: str,
    kb_id: str | None,
    export_name: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    with httpx.Client(base_url=api_base, timeout=60.0, follow_redirects=True) as client:
        health_payload = load_health(client)
        login_payload = login(client, email=email, password=password)
        kb = choose_knowledge_base(client, preferred_kb_id=kb_id)
        results: list[dict[str, Any]] = []
        for scenario in API_SCENARIOS:
            session_id = create_session(client, kb["kb_id"], f"labor-demo-{scenario['name']}")
            if scenario.get("case_profile_patch"):
                patch_case_profile(client, session_id, scenario["case_profile_patch"])
            payload = send_message(client, session_id, scenario["query"])
            follow_up = field_labels(payload.get("follow_up_fields") or [])
            memo_text = build_consultation_memo_text(
                case_profile=payload.get("case_profile"),
                assistant_content=payload.get("answer_md") or "",
                workflow_payload=payload,
            )
            results.append(
                {
                    "name": scenario["name"],
                    "query": scenario["query"],
                    "workflow": payload,
                    "follow_up_labels": follow_up,
                    "assistant_content": payload.get("answer_md") or "",
                    "memo_filename": export_name,
                    "memo_preview": " / ".join(memo_text.splitlines()[:6]),
                    "citations": [
                        {
                            "title": item.get("source", {}).get("title"),
                            "doc_id": item.get("doc_id"),
                            "page": item.get("location", {}).get("page"),
                        }
                        for item in (payload.get("citations") or [])
                    ],
                }
            )
        return results, {
            "kb_id": kb["kb_id"],
            "kb_name": normalize_demo_kb_name(kb.get("name")),
            "runtime_profile": health_payload.get("runtime_profile"),
        }


def render_markdown_report(*, mode: str, generated_at: datetime, results: list[dict[str, Any]], kb_meta: dict[str, Any] | None) -> str:
    lines = [
        "# 劳动争议闭环演示版验收记录",
        "",
        "## 验收说明",
        f"- 方式：{'真实 Docker / API 验收' if mode == 'api' else '离线规则验收'}",
        f"- 时间：{generated_at.strftime('%Y-%m-%d %H:%M:%S')}",
        "- 固定检查项：阶段栏、缺失字段、测算卡片、证据清单、路径建议、咨询纪要导出、知识库命中材料。",
    ]
    if kb_meta:
        lines.append(f"- 知识库：`{kb_meta['kb_name']}` / `{kb_meta['kb_id']}`")
        runtime_profile = kb_meta.get("runtime_profile") or {}
        if runtime_profile:
            lines.append(
                "- 运行模式："
                f"`{runtime_profile.get('label')}` / "
                f"embedding={runtime_profile.get('configured_embedding_provider')} / "
                f"rerank={runtime_profile.get('configured_rerank_provider')}"
            )
    lines.append("")

    for index, result in enumerate(results, start=1):
        payload = result["workflow"]
        compensation_items = payload.get("compensation_summary", {}).get("items") if payload.get("compensation_summary") else []
        compensation_summary = (
            "；".join(
                f"{item['title']}（{'预计 ' + str(item['amount']) + ' 元' if item.get('amount') is not None else '暂无明确金额'}）"
                for item in compensation_items
            )
            if compensation_items
            else "无"
        )
        evidence_titles = "、".join(item["title"] for item in (payload.get("evidence_checklist") or [])) or "无"
        action_titles = "、".join(item["title"] for item in (payload.get("action_plan") or [])) or "无"
        hit_titles = "、".join(filter(None, (item.get("title") for item in result["citations"]))) or "无"
        response_sample = {
            "workflow_stage": payload.get("workflow_stage"),
            "identified_issues": payload.get("identified_issues"),
            "can_estimate_compensation": payload.get("can_estimate_compensation"),
            "follow_up_fields": payload.get("follow_up_fields"),
        }
        lines.extend(
            [
                f"## {index}. {result['name']}",
                f"- 用户输入：`{result['query']}`",
                f"- 当前阶段：`{payload['workflow_stage']}` / {STAGE_LABELS[payload['workflow_stage']]}",
                f"- 缺失字段：{'、'.join(result['follow_up_labels']) if result['follow_up_labels'] else '无'}",
                f"- 测算卡片：{compensation_summary}",
                f"- 证据清单：{evidence_titles}",
                f"- 路径建议：{action_titles}",
                f"- 纪要导出：可生成 `{result['memo_filename']}`，预览：{result['memo_preview']}",
                f"- 命中材料：{hit_titles}",
                f"- 接口样例：```json\n{json.dumps(response_sample, ensure_ascii=False, indent=2)}\n```",
                "",
            ]
        )
    return "\n".join(lines)


def write_samples(path: Path, *, mode: str, results: list[dict[str, Any]], kb_meta: dict[str, Any] | None) -> None:
    payload = {
        "mode": mode,
        "kb": kb_meta,
        "items": [
            {
                "name": result["name"],
                "query": result["query"],
                "response": {
                    "workflow_stage": result["workflow"].get("workflow_stage"),
                    "identified_issues": result["workflow"].get("identified_issues"),
                    "can_estimate_compensation": result["workflow"].get("can_estimate_compensation"),
                    "compensation_summary": result["workflow"].get("compensation_summary"),
                    "evidence_checklist": result["workflow"].get("evidence_checklist"),
                    "action_plan": result["workflow"].get("action_plan"),
                    "consultation_summary": result["workflow"].get("consultation_summary"),
                    "citations": result["citations"],
                },
            }
            for result in results
        ],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="生成劳动争议演示验收报告")
    parser.add_argument("--mode", choices=["api", "offline"], default="api", help="验收模式")
    parser.add_argument("--api-base", default=DEFAULT_API_BASE, help="后端 API 地址")
    parser.add_argument("--admin-email", default=DEFAULT_ADMIN_EMAIL, help="管理员邮箱")
    parser.add_argument("--admin-password", default=None, help="管理员密码")
    parser.add_argument("--kb-id", default=None, help="指定知识库 ID")
    parser.add_argument(
        "--report-path",
        default=str(REPO_ROOT / "docs" / "labor-demo-acceptance-report.md"),
        help="Markdown 报告输出路径",
    )
    parser.add_argument(
        "--samples-path",
        default=str(REPO_ROOT / "docs" / "labor-demo-acceptance-samples.json"),
        help="接口样例 JSON 输出路径",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    report_path = Path(args.report_path)
    samples_path = Path(args.samples_path)
    generated_at = datetime.now()
    export_name = build_consultation_memo_filename(generated_at)

    if args.mode == "api":
        admin_email, admin_password = resolve_admin_credentials(args.admin_email, args.admin_password, purpose="演示 API 验收")
        results, kb_meta = render_api_results(
            api_base=args.api_base,
            email=admin_email,
            password=admin_password,
            kb_id=args.kb_id,
            export_name=export_name,
        )
    else:
        results = [render_offline_result(export_name, scenario) for scenario in OFFLINE_SCENARIOS]
        kb_meta = None

    markdown = render_markdown_report(mode=args.mode, generated_at=generated_at, results=results, kb_meta=kb_meta)
    report_path.write_text(markdown, encoding="utf-8")
    write_samples(samples_path, mode=args.mode, results=results, kb_meta=kb_meta)
    print(markdown)


if __name__ == "__main__":
    main()

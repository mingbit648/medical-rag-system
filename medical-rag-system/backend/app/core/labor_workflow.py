import re
from datetime import date
from typing import Any, Dict, List, Literal, Optional, Sequence

from app.core.chat_intent import ChatIntent, ChatResponseMode


WorkflowStage = Literal[
    "intake",
    "clarify",
    "issue_identification",
    "compensation_estimate",
    "evidence_checklist",
    "action_plan",
    "summary",
]

IssueCode = Literal[
    "unsigned_contract",
    "dismissal_compensation",
    "wage_arrears",
    "social_insurance",
    "overtime_pay",
]

ClaimType = Literal[
    "double_salary",
    "dismissal_compensation",
    "wage_arrears",
    "social_insurance",
    "overtime_pay",
]

ISSUE_LABELS: Dict[IssueCode, str] = {
    "unsigned_contract": "未签劳动合同",
    "dismissal_compensation": "解除/辞退补偿",
    "wage_arrears": "拖欠工资",
    "social_insurance": "社保缴纳争议",
    "overtime_pay": "加班费争议",
}

ISSUE_REQUIRED_FIELDS: Dict[IssueCode, List[str]] = {
    "unsigned_contract": [
        "labor.employment_start_date",
        "labor.termination_date",
        "labor.avg_month_salary",
    ],
    "dismissal_compensation": [
        "labor.employment_start_date",
        "labor.termination_date",
        "labor.avg_month_salary",
    ],
    "wage_arrears": ["labor.wage_arrears_amount_or_months"],
}

ISSUE_TO_CLAIMS: Dict[IssueCode, Dict[str, str]] = {
    "unsigned_contract": {
        "claim_type": "double_salary",
        "title": "主张未签劳动合同双倍工资差额",
        "reasoning": "如用工超过一个月仍未签订书面劳动合同，通常需要结合入职时间、补签情况和工资口径核算双倍工资差额。",
    },
    "dismissal_compensation": {
        "claim_type": "dismissal_compensation",
        "title": "主张解除/辞退经济补偿或赔偿",
        "reasoning": "需要结合解除原因、通知方式、规章制度依据和工作年限判断是经济补偿还是违法解除赔偿。",
    },
    "wage_arrears": {
        "claim_type": "wage_arrears",
        "title": "主张补发拖欠工资",
        "reasoning": "拖欠工资通常按实际欠付金额主张，同时应固定薪资约定、工资条、银行流水和催薪记录。",
    },
    "social_insurance": {
        "claim_type": "social_insurance",
        "title": "主张补缴社保或相应损失",
        "reasoning": "社保争议通常需要先核验缴费明细、劳动关系期间和用人单位参保主体，再判断补缴或损失主张路径。",
    },
    "overtime_pay": {
        "claim_type": "overtime_pay",
        "title": "主张支付加班费",
        "reasoning": "加班费主张依赖考勤、排班、审批和实际工作记录，需先固定加班事实及工资基数。",
    },
}

COMMON_EVIDENCE_REQUIREMENTS: List[Dict[str, str]] = [
    {
        "issue_code": "common",
        "title": "劳动关系证明",
        "purpose": "证明双方存在劳动关系和用工事实。",
        "priority": "high",
        "source_hint": "如录用通知、工牌、考勤、工作群记录、工资转账记录。",
    }
]

ISSUE_EVIDENCE_REQUIREMENTS: Dict[IssueCode, List[Dict[str, str]]] = {
    "unsigned_contract": [
        {
            "issue_code": "unsigned_contract",
            "title": "未签合同证明",
            "purpose": "证明用工期间未订立书面劳动合同。",
            "priority": "high",
            "source_hint": "保存劳动合同空白页、催签记录、入职登记表或录音。",
        }
    ],
    "dismissal_compensation": [
        {
            "issue_code": "dismissal_compensation",
            "title": "解除通知与沟通记录",
            "purpose": "证明解除/辞退事实、理由和时间点。",
            "priority": "high",
            "source_hint": "如辞退通知、裁员公告、微信聊天、录音。",
        }
    ],
    "wage_arrears": [
        {
            "issue_code": "wage_arrears",
            "title": "工资欠付证明",
            "purpose": "证明工资约定、欠付金额或欠付月份。",
            "priority": "high",
            "source_hint": "如工资条、银行流水、薪资约定、催薪通知。",
        }
    ],
    "social_insurance": [
        {
            "issue_code": "social_insurance",
            "title": "社保缴纳记录",
            "purpose": "证明未缴、漏缴或少缴情况。",
            "priority": "medium",
            "source_hint": "拉取社保缴费明细，确认未缴或少缴情形。",
        }
    ],
    "overtime_pay": [
        {
            "issue_code": "overtime_pay",
            "title": "加班事实证明",
            "purpose": "证明存在加班安排及加班时长。",
            "priority": "medium",
            "source_hint": "如考勤、审批记录、工作日志、门禁记录。",
        }
    ],
}

STAGE_CATEGORY_WEIGHTS: Dict[str, Dict[str, float]] = {
    "issue_identification": {
        "法条": 1.25,
        "司法解释": 1.20,
        "指导意见": 1.18,
        "裁判规则": 1.08,
    },
    "compensation_estimate": {
        "法条": 1.28,
        "司法解释": 1.22,
        "指导意见": 1.18,
        "裁判规则": 1.06,
    },
    "evidence_checklist": {
        "企业制度": 1.12,
        "证据样本": 1.15,
        "文书模板": 1.08,
        "仲裁流程": 1.05,
    },
    "action_plan": {
        "仲裁流程": 1.25,
        "文书模板": 1.18,
        "法条": 1.08,
    },
    "summary": {
        "文书模板": 1.18,
        "法条": 1.12,
        "司法解释": 1.10,
    },
}

SUMMARY_KEYWORDS = (
    "咨询纪要",
    "纪要",
    "总结",
    "汇总",
    "导出",
    "整理一下",
    "帮我整理",
)
EVIDENCE_KEYWORDS = ("证据", "材料", "清单", "证明", "准备什么", "要准备什么")
ACTION_KEYWORDS = ("仲裁", "投诉", "流程", "怎么办", "怎么处理", "下一步", "维权", "申请")
COMPENSATION_KEYWORDS = ("赔偿", "补偿", "双倍工资", "经济补偿", "赔多少钱", "补多少钱", "测算", "算一下")
LABOR_CONTEXT_KEYWORDS = (
    "劳动",
    "工资",
    "欠薪",
    "社保",
    "加班",
    "辞退",
    "裁员",
    "解除",
    "离职",
    "仲裁",
    "劳动合同",
)


def get_workflow_category_weight(stage: str, category: Optional[str]) -> float:
    if not category:
        return 1.0
    normalized = str(category).strip()
    if not normalized:
        return 1.0
    stage_weights = STAGE_CATEGORY_WEIGHTS.get(stage, {})
    for keyword, weight in stage_weights.items():
        if keyword in normalized:
            return weight
    return 1.0


def build_labor_workflow_payload(
    *,
    query: str,
    case_profile: Optional[Dict[str, Any]],
    intent: ChatIntent,
    response_mode: ChatResponseMode,
    evidence_count: int,
) -> Dict[str, Any]:
    profile = case_profile or {}
    labor = profile.get("labor") or {}
    base_missing_fields = list(profile.get("missing_fields") or [])
    identified_issue_codes = identify_labor_issues(profile, query)
    identified_issues = [ISSUE_LABELS[code] for code in identified_issue_codes]

    compensation_summary = build_compensation_summary(profile, identified_issue_codes)
    claim_items = build_claim_items(profile, identified_issue_codes, compensation_summary)
    evidence_requirements = build_evidence_requirements(profile, identified_issue_codes)
    evidence_checklist = build_evidence_checklist(evidence_requirements)
    action_plan = build_action_plan(profile, identified_issue_codes, response_mode)
    can_estimate_compensation = _has_explicit_compensation_amount(compensation_summary)

    requested_stage = determine_requested_stage(
        query=query,
        profile=profile,
        intent=intent,
        identified_issue_codes=identified_issue_codes,
        can_estimate_compensation=can_estimate_compensation,
    )
    issue_required_fields = collect_issue_required_fields(identified_issue_codes)
    blocking_missing_fields = determine_blocking_missing_fields(
        profile=profile,
        requested_stage=requested_stage,
        issue_required_fields=issue_required_fields,
    )
    follow_up_fields = merge_follow_up_fields(
        base_missing_fields,
        issue_required_fields,
        profile=profile,
    )
    workflow_stage = determine_workflow_stage(
        intent=intent,
        query=query,
        profile=profile,
        requested_stage=requested_stage,
        identified_issue_codes=identified_issue_codes,
        blocking_missing_fields=blocking_missing_fields,
    )

    # 在 intake / clarify 且尚未识别出具体争议点时，不要提前塞入证据与路径建议，
    # 否则“只有一句怎么办”这类场景会出现明显假阳性。
    if not identified_issue_codes and workflow_stage in {"intake", "clarify"}:
        claim_items = []
        evidence_requirements = []
        evidence_checklist = []
        action_plan = []

    consultation_summary = build_consultation_summary(
        profile=profile,
        identified_issues=identified_issues,
        compensation_summary=compensation_summary,
        evidence_checklist=evidence_checklist,
        action_plan=action_plan,
        response_mode=response_mode,
        evidence_count=evidence_count,
    )
    if not identified_issue_codes and workflow_stage in {"intake", "clarify"}:
        consultation_summary = None

    labor_snapshot = {
        "termination_reason": _clean_text(labor.get("termination_reason")),
        "social_insurance_status": labor.get("social_insurance_status"),
        "wage_arrears_status": labor.get("wage_arrears_status"),
        "wage_arrears_amount_or_months": _clean_text(labor.get("wage_arrears_amount_or_months")),
        "overtime_dispute": labor.get("overtime_dispute"),
    }

    return {
        "workflow_stage": workflow_stage,
        "identified_issue_codes": identified_issue_codes,
        "identified_issues": identified_issues,
        "can_estimate_compensation": can_estimate_compensation,
        "claim_items": claim_items,
        "evidence_requirements": evidence_requirements,
        "compensation_summary": compensation_summary if compensation_summary.get("items") else None,
        "evidence_checklist": evidence_checklist,
        "action_plan": action_plan,
        "consultation_summary": consultation_summary,
        "missing_case_fields": base_missing_fields,
        "follow_up_fields": follow_up_fields,
        "blocking_missing_fields": blocking_missing_fields,
        "labor_snapshot": labor_snapshot,
    }


def determine_requested_stage(
    *,
    query: str,
    profile: Dict[str, Any],
    intent: ChatIntent,
    identified_issue_codes: List[IssueCode],
    can_estimate_compensation: bool,
) -> WorkflowStage:
    if _asks_for_summary(query):
        return "summary"
    if _asks_for_evidence(query):
        return "evidence_checklist"
    if _asks_for_action(query):
        return "action_plan"
    if _asks_for_compensation(query):
        return "compensation_estimate"
    if can_estimate_compensation:
        return "compensation_estimate"
    if identified_issue_codes:
        return "issue_identification"
    if intent == "clarify" and not _is_labor_context(profile, query):
        return "intake"
    return "intake"


def determine_workflow_stage(
    *,
    intent: ChatIntent,
    query: str,
    profile: Dict[str, Any],
    requested_stage: WorkflowStage,
    identified_issue_codes: List[IssueCode],
    blocking_missing_fields: List[str],
) -> WorkflowStage:
    if intent == "smalltalk":
        return "intake"

    has_labor_context = _is_labor_context(profile, query)
    if not has_labor_context and not identified_issue_codes:
        return "intake"

    if blocking_missing_fields:
        return "clarify"

    if requested_stage == "summary":
        return "summary"
    if requested_stage == "evidence_checklist":
        return "evidence_checklist"
    if requested_stage == "action_plan":
        return "action_plan"
    if requested_stage == "compensation_estimate":
        return "compensation_estimate"
    if identified_issue_codes:
        return "issue_identification"
    if intent == "clarify":
        return "clarify"
    return "intake"


def identify_labor_issues(profile: Dict[str, Any], query: str) -> List[IssueCode]:
    issues: List[IssueCode] = []
    labor = profile.get("labor") or {}
    text = (query or "").strip()

    if labor.get("contract_status") == "unsigned":
        issues.append("unsigned_contract")
    if labor.get("employment_status") == "dismissed" or any(keyword in text for keyword in ("辞退", "裁员", "解除", "开除")):
        issues.append("dismissal_compensation")
    if (
        labor.get("salary_status") == "owed"
        or labor.get("wage_arrears_status") == "owed"
        or any(keyword in text for keyword in ("欠薪", "拖欠工资", "工资没发", "工资未发"))
    ):
        issues.append("wage_arrears")
    if labor.get("social_insurance_status") in {"unpaid", "partial"} or "社保" in text:
        issues.append("social_insurance")
    if labor.get("overtime_dispute") == "yes" or "加班" in text:
        issues.append("overtime_pay")

    deduped: List[IssueCode] = []
    for issue in issues:
        if issue not in deduped:
            deduped.append(issue)
    return deduped


def collect_issue_required_fields(identified_issue_codes: Sequence[IssueCode]) -> List[str]:
    fields: List[str] = []
    for issue_code in identified_issue_codes:
        fields.extend(ISSUE_REQUIRED_FIELDS.get(issue_code, []))
    return _merge_unique(fields)


def determine_blocking_missing_fields(
    *,
    profile: Dict[str, Any],
    requested_stage: WorkflowStage,
    issue_required_fields: List[str],
) -> List[str]:
    if requested_stage not in {"compensation_estimate", "summary"}:
        return []
    return [field for field in issue_required_fields if not _has_field_value(profile, field)]


def merge_follow_up_fields(
    base_missing_fields: Sequence[str],
    issue_required_fields: Sequence[str],
    *,
    profile: Dict[str, Any],
) -> List[str]:
    combined = list(base_missing_fields)
    combined.extend(field for field in issue_required_fields if not _has_field_value(profile, field))
    return _merge_unique(combined)


def build_compensation_summary(profile: Dict[str, Any], identified_issue_codes: List[IssueCode]) -> Dict[str, Any]:
    labor = profile.get("labor") or {}
    items: List[Dict[str, Any]] = []
    total_amount = 0.0

    avg_month_salary = _parse_amount(labor.get("avg_month_salary"))
    service_months = _estimate_service_months(
        labor.get("employment_start_date"),
        labor.get("termination_date"),
    )

    if "unsigned_contract" in identified_issue_codes and avg_month_salary and service_months and service_months > 1:
        payable_months = min(max(service_months - 1, 0.0), 11.0)
        amount = round(avg_month_salary * payable_months, 2)
        total_amount += amount
        items.append(
            {
                "title": "未签劳动合同双倍工资提示",
                "amount": amount,
                "formula": f"{_format_amount(avg_month_salary)} × {round(payable_months, 2)} 月",
                "detail": "规则测算基于未签劳动合同且已超过一个月的在职期间，实际认定仍取决于入职时间、补签时间和当地裁判口径。",
            }
        )

    if "dismissal_compensation" in identified_issue_codes and avg_month_salary and service_months:
        compensation_months = _compute_compensation_months(service_months)
        amount = round(avg_month_salary * compensation_months, 2)
        total_amount += amount
        items.append(
            {
                "title": "解除/辞退经济补偿估算",
                "amount": amount,
                "formula": f"{_format_amount(avg_month_salary)} × {compensation_months} 月",
                "detail": "规则测算按工作年限折算补偿月数，仅作演示用途；是否属于违法解除、是否应支付赔偿金需结合解除原因另行判断。",
            }
        )

    wage_arrears_text = _clean_text(labor.get("wage_arrears_amount_or_months"))
    if "wage_arrears" in identified_issue_codes:
        amount = _parse_amount(wage_arrears_text)
        items.append(
            {
                "title": "拖欠工资处理提示",
                "amount": amount,
                "formula": wage_arrears_text or "需补充拖欠金额或拖欠月数",
                "detail": "拖欠工资部分通常按实际欠付金额主张，同时可并行投诉或申请仲裁。",
            }
        )
        if amount is not None:
            total_amount += float(amount)

    return {
        "currency": "CNY",
        "items": items,
        "total_amount": round(total_amount, 2) if total_amount > 0 else None,
        "caution": "以下结果为规则测算，实际金额需结合解除原因、工资口径、证据充分程度和当地裁判规则核实。",
    }


def build_claim_items(
    profile: Dict[str, Any],
    identified_issue_codes: List[IssueCode],
    compensation_summary: Dict[str, Any],
) -> List[Dict[str, Any]]:
    compensation_lookup: Dict[str, Dict[str, Any]] = {
        str(item.get("title") or "").strip(): item
        for item in compensation_summary.get("items") or []
        if str(item.get("title") or "").strip()
    }
    items: List[Dict[str, Any]] = []
    for issue_code in identified_issue_codes:
        claim_meta = ISSUE_TO_CLAIMS.get(issue_code)
        if not claim_meta:
            continue
        blocking_fields = [field for field in ISSUE_REQUIRED_FIELDS.get(issue_code, []) if not _has_field_value(profile, field)]
        compensation_item = _resolve_claim_compensation_item(issue_code, compensation_lookup)
        items.append(
            {
                "claim_type": claim_meta["claim_type"],
                "title": claim_meta["title"],
                "status": "needs_info" if blocking_fields else "ready",
                "blocking_fields": blocking_fields,
                "estimated_amount": compensation_item.get("amount") if compensation_item else None,
                "formula": compensation_item.get("formula") if compensation_item else None,
                "reasoning": claim_meta["reasoning"],
                "note": None,
            }
        )
    return items


def build_evidence_requirements(profile: Dict[str, Any], identified_issue_codes: List[IssueCode]) -> List[Dict[str, str]]:
    del profile  # 当前版本先按争议点生成标准化证据矩阵，证据状态由工作台维护。
    merged: List[Dict[str, str]] = [dict(item) for item in COMMON_EVIDENCE_REQUIREMENTS]
    for issue_code in identified_issue_codes:
        merged.extend(dict(item) for item in ISSUE_EVIDENCE_REQUIREMENTS.get(issue_code, []))
    deduped: List[Dict[str, str]] = []
    seen_titles: set[str] = set()
    for item in merged:
        title = str(item.get("title") or "").strip()
        if not title or title in seen_titles:
            continue
        seen_titles.add(title)
        deduped.append(item)
    return deduped


def build_evidence_checklist(evidence_requirements: List[Dict[str, str]]) -> List[Dict[str, str]]:
    return [
        {
            "title": item.get("title", "未命名证据"),
            "detail": item.get("source_hint") or item.get("purpose") or "待补充",
        }
        for item in evidence_requirements
    ]


def build_action_plan(
    profile: Dict[str, Any],
    identified_issue_codes: List[IssueCode],
    response_mode: ChatResponseMode,
) -> List[Dict[str, str]]:
    labor = profile.get("labor") or {}
    action_plan: List[Dict[str, str]] = []

    action_plan.append({"title": "先补齐案情关键信息", "detail": "确认入职时间、解除时间、月工资、解除原因和争议地区。"})
    if "wage_arrears" in identified_issue_codes:
        action_plan.append({"title": "同步保全工资证据", "detail": "优先固定工资约定、银行流水、催薪记录，再考虑投诉或仲裁。"})
    if "dismissal_compensation" in identified_issue_codes:
        action_plan.append({"title": "判断解除是否合法", "detail": "核对辞退理由、通知方式和是否存在规章制度依据。"})
    if response_mode == "legal_without_evidence":
        action_plan.append({"title": "补充知识库或法规依据", "detail": "当前回答没有命中知识库证据，演示时建议补充法条、司法解释和流程材料。"})
    action_plan.append({"title": "准备劳动仲裁路径", "detail": "如协商无果，整理证据清单、仲裁请求事项和时间线。"})

    if labor.get("dispute_stage") in {"complaint", "arbitration", "litigation"}:
        action_plan.append({"title": "更新当前维权进度", "detail": "你已进入正式维权阶段，下一轮重点补材料和请求事项。"})

    return action_plan


def build_consultation_summary(
    *,
    profile: Dict[str, Any],
    identified_issues: List[str],
    compensation_summary: Dict[str, Any],
    evidence_checklist: List[Dict[str, str]],
    action_plan: List[Dict[str, str]],
    response_mode: ChatResponseMode,
    evidence_count: int,
) -> str:
    parts: List[str] = []

    facts = []
    if profile.get("incident_region"):
        facts.append(f"地区：{profile['incident_region']}")
    if profile.get("incident_time"):
        facts.append(f"时间：{profile['incident_time']}")
    if profile.get("claim_goal"):
        facts.append(f"诉求：{profile['claim_goal']}")
    labor = profile.get("labor") or {}
    if labor.get("termination_reason"):
        facts.append(f"解除原因：{labor['termination_reason']}")
    if facts:
        parts.append("案情摘要：" + "；".join(facts))

    if identified_issues:
        parts.append("争议焦点：" + "、".join(identified_issues))

    if compensation_summary.get("items"):
        compensation_lines = []
        for item in compensation_summary["items"]:
            amount = f"，预计金额 {_format_amount(item['amount'])} 元" if item.get("amount") is not None else ""
            compensation_lines.append(f"{item['title']}（{item.get('formula') or '待补充'}{amount}）")
        parts.append("赔偿/补偿估算：" + "；".join(compensation_lines))

    if evidence_checklist:
        parts.append("证据清单：" + "；".join(item["title"] for item in evidence_checklist[:4]))

    if action_plan:
        parts.append("下一步路径：" + "；".join(item["title"] for item in action_plan[:3]))

    if response_mode == "legal_without_evidence":
        parts.append("说明：本轮判断未直接引用当前知识库材料。")
    elif evidence_count > 0:
        parts.append(f"说明：本轮已结合当前知识库中的 {evidence_count} 条证据。")

    return "\n".join(parts)


def _asks_for_summary(query: str) -> bool:
    text = _normalize_query(query)
    return any(keyword in text for keyword in SUMMARY_KEYWORDS)


def _asks_for_evidence(query: str) -> bool:
    text = _normalize_query(query)
    return any(keyword in text for keyword in EVIDENCE_KEYWORDS)


def _asks_for_action(query: str) -> bool:
    text = _normalize_query(query)
    return any(keyword in text for keyword in ACTION_KEYWORDS)


def _asks_for_compensation(query: str) -> bool:
    text = _normalize_query(query)
    return any(keyword in text for keyword in COMPENSATION_KEYWORDS)


def _is_labor_context(profile: Dict[str, Any], query: str) -> bool:
    if profile.get("matter_type") == "labor":
        return True
    text = _normalize_query(query)
    return any(keyword in text for keyword in LABOR_CONTEXT_KEYWORDS)


def _has_explicit_compensation_amount(summary: Dict[str, Any]) -> bool:
    for item in summary.get("items") or []:
        if item.get("amount") is not None:
            return True
    return False


def _merge_unique(values: Sequence[str]) -> List[str]:
    merged: List[str] = []
    for value in values:
        normalized = str(value).strip()
        if normalized and normalized not in merged:
            merged.append(normalized)
    return merged


def _has_field_value(profile: Dict[str, Any], field_key: str) -> bool:
    value = profile
    for part in field_key.split("."):
        if not isinstance(value, dict):
            return False
        value = value.get(part)
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    return True


def _normalize_query(value: str) -> str:
    return re.sub(r"\s+", "", (value or "").strip())


def _parse_amount(value: Any) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return round(float(value), 2)
    text = str(value).replace(",", "").replace("元", "").strip()
    match = re.search(r"(\d+(?:\.\d+)?)", text)
    if not match:
        return None
    return round(float(match.group(1)), 2)


def _clean_text(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = " ".join(str(value).split()).strip()
    return text or None


def _estimate_service_months(start_value: Any, end_value: Any) -> Optional[float]:
    start_date = _parse_date(start_value)
    end_date = _parse_date(end_value)
    if not start_date or not end_date or end_date < start_date:
        return None
    months = (end_date.year - start_date.year) * 12 + (end_date.month - start_date.month)
    if end_date.day >= start_date.day:
        months += 1
    return round(max(months, 0), 2)


def _parse_date(value: Any) -> Optional[date]:
    text = _clean_text(value)
    if not text:
        return None
    normalized = (
        text.replace("年", "-")
        .replace("月", "-")
        .replace("日", "")
        .replace("/", "-")
        .replace(".", "-")
    )
    normalized = re.sub(r"-{2,}", "-", normalized).strip("-")
    patterns = ("%Y-%m-%d", "%Y-%m")
    for fmt in patterns:
        try:
            parsed = date.fromisoformat(normalized if fmt == "%Y-%m-%d" else f"{normalized}-01")
            return parsed
        except ValueError:
            continue
    return None


def _compute_compensation_months(service_months: float) -> float:
    years = int(service_months // 12)
    remainder = service_months - years * 12
    if remainder <= 0:
        return float(years)
    if remainder < 6:
        return float(years) + 0.5
    return float(years) + 1.0


def _format_amount(value: Any) -> str:
    amount = _parse_amount(value)
    if amount is None:
        return "待补充"
    return f"{amount:.2f}".rstrip("0").rstrip(".")


def _resolve_claim_compensation_item(issue_code: IssueCode, compensation_lookup: Dict[str, Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    title_map: Dict[IssueCode, str] = {
        "unsigned_contract": "未签劳动合同双倍工资提示",
        "dismissal_compensation": "解除/辞退经济补偿估算",
        "wage_arrears": "拖欠工资处理提示",
    }
    title = title_map.get(issue_code)
    if not title:
        return None
    return compensation_lookup.get(title)

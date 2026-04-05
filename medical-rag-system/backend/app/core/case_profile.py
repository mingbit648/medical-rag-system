import re
from copy import deepcopy
from typing import Any, Dict, List, Literal, Optional

from app.core.text_utils import now_iso

CaseProfileCompleteness = Literal["empty", "partial", "ready"]
CaseProfileSource = Literal["user_edit", "query_extract"]

CaseProfileFieldKey = Literal[
    "matter_type",
    "incident_time",
    "incident_region",
    "user_role",
    "claim_goal",
    "facts_summary",
    "labor.employment_status",
    "labor.contract_status",
    "labor.salary_status",
    "labor.dispute_stage",
    "labor.employment_start_date",
    "labor.termination_date",
    "labor.avg_month_salary",
    "labor.termination_reason",
    "labor.social_insurance_status",
    "labor.wage_arrears_status",
    "labor.wage_arrears_amount_or_months",
    "labor.overtime_dispute",
]

FIELD_LABELS: Dict[str, str] = {
    "matter_type": "纠纷类型",
    "incident_time": "发生时间",
    "incident_region": "发生地区",
    "user_role": "你的身份角色",
    "claim_goal": "核心诉求",
    "facts_summary": "案情简述",
    "labor.employment_status": "当前状态",
    "labor.contract_status": "合同情况",
    "labor.salary_status": "工资状态",
    "labor.dispute_stage": "维权阶段",
    "labor.employment_start_date": "入职时间",
    "labor.termination_date": "解除/离职时间",
    "labor.avg_month_salary": "月平均工资",
    "labor.termination_reason": "解除/辞退原因",
    "labor.social_insurance_status": "社保情况",
    "labor.wage_arrears_status": "欠薪情况",
    "labor.wage_arrears_amount_or_months": "欠薪金额/月份",
    "labor.overtime_dispute": "加班费争议",
}

MATTER_TYPES = {"labor", "contract", "loan", "marriage", "tort", "other"}
LABOR_EMPLOYMENT_STATUSES = {"dismissed", "resigned", "employed"}
LABOR_CONTRACT_STATUSES = {"unsigned", "signed", "unknown"}
LABOR_SALARY_STATUSES = {"owed", "normal", "unknown"}
LABOR_DISPUTE_STAGES = {"negotiation", "complaint", "arbitration", "litigation", "unknown"}
LABOR_SOCIAL_INSURANCE_STATUSES = {"paid", "unpaid", "partial", "unknown"}
LABOR_WAGE_ARREARS_STATUSES = {"owed", "none", "unknown"}
LABOR_OVERTIME_DISPUTES = {"yes", "no", "unknown"}

UNSIGNED_CONTRACT_KEYWORDS = (
    "没签劳动合同",
    "未签劳动合同",
    "没有签劳动合同",
    "未订立书面劳动合同",
    "没有订立书面劳动合同",
    "没给我签劳动合同",
    "没给他签劳动合同",
    "没给员工签劳动合同",
    "一直没给我签劳动合同",
    "公司一直没给我签劳动合同",
    "没签书面劳动合同",
    "未签书面劳动合同",
    "没签合同",
    "未签合同",
    "没有签合同",
    "没有劳动合同",
    "没有书面劳动合同",
)
SIGNED_CONTRACT_KEYWORDS = (
    "签了劳动合同",
    "已签劳动合同",
    "签订了劳动合同",
    "已经签了劳动合同",
    "已经签订劳动合同",
    "签了合同",
    "已签合同",
    "签订了合同",
)

GENERAL_REQUIRED_FIELDS = [
    "matter_type",
    "incident_time",
    "incident_region",
    "claim_goal",
]
LABOR_REQUIRED_FIELDS = [
    "user_role",
    "labor.employment_status",
    "labor.contract_status",
]

PROVINCE_PATTERN = (
    r"(北京|上海|天津|重庆|广东|江苏|浙江|山东|河南|河北|四川|湖北|湖南|福建|安徽|江西|陕西|辽宁|吉林|黑龙江|"
    r"山西|广西|海南|云南|贵州|甘肃|青海|内蒙古|宁夏|新疆|西藏|台湾)"
)
CITY_PATTERN = (
    r"(深圳|广州|杭州|南京|苏州|成都|武汉|西安|长沙|郑州|青岛|宁波|厦门|东莞|佛山|昆明|合肥|南昌|福州|"
    r"济南|沈阳|大连|长春|哈尔滨|太原|石家庄|南宁|海口|贵阳|兰州|乌鲁木齐|呼和浩特|银川|拉萨|西宁|香港|澳门)"
)
TIME_PATTERNS = [
    re.compile(r"\d{4}年\d{1,2}月(?:\d{1,2}日)?"),
    re.compile(r"\d{1,2}月\d{1,2}日"),
    re.compile(r"(?:近|最近)?\d{1,2}(?:天|周|个月|月|年)"),
    re.compile(r"(上个月|这个月|本月|去年|今年|昨天|今天|前天|半年前|半个月前|两个月前|三个月前)"),
]


def create_empty_case_profile() -> Dict[str, Any]:
    return {
        "version": 1,
        "matter_type": None,
        "incident_time": None,
        "incident_region": None,
        "user_role": None,
        "claim_goal": None,
        "facts_summary": None,
        "labor": {
            "employment_status": None,
            "contract_status": None,
            "salary_status": None,
            "dispute_stage": None,
            "employment_start_date": None,
            "termination_date": None,
            "avg_month_salary": None,
            "termination_reason": None,
            "social_insurance_status": None,
            "wage_arrears_status": None,
            "wage_arrears_amount_or_months": None,
            "overtime_dispute": None,
        },
        "completeness": "empty",
        "missing_fields": [],
        "last_updated_at": None,
        "field_sources": {},
    }


def normalize_case_profile(raw_profile: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    profile = create_empty_case_profile()
    source = raw_profile or {}
    labor_source = source.get("labor") or {}
    field_sources = source.get("field_sources") or {}

    profile["version"] = 1
    profile["matter_type"] = _normalize_enum(source.get("matter_type"), MATTER_TYPES)
    profile["incident_time"] = _normalize_text(source.get("incident_time"))
    profile["incident_region"] = _normalize_text(source.get("incident_region"))
    profile["user_role"] = _normalize_text(source.get("user_role"))
    profile["claim_goal"] = _normalize_text(source.get("claim_goal"))
    profile["facts_summary"] = _normalize_text(source.get("facts_summary"))
    profile["labor"] = {
        "employment_status": _normalize_enum(labor_source.get("employment_status"), LABOR_EMPLOYMENT_STATUSES),
        "contract_status": _normalize_enum(labor_source.get("contract_status"), LABOR_CONTRACT_STATUSES),
        "salary_status": _normalize_enum(labor_source.get("salary_status"), LABOR_SALARY_STATUSES),
        "dispute_stage": _normalize_enum(labor_source.get("dispute_stage"), LABOR_DISPUTE_STAGES),
        "employment_start_date": _normalize_text(labor_source.get("employment_start_date")),
        "termination_date": _normalize_text(labor_source.get("termination_date")),
        "avg_month_salary": _normalize_text(labor_source.get("avg_month_salary")),
        "termination_reason": _normalize_text(labor_source.get("termination_reason")),
        "social_insurance_status": _normalize_enum(labor_source.get("social_insurance_status"), LABOR_SOCIAL_INSURANCE_STATUSES),
        "wage_arrears_status": _normalize_enum(labor_source.get("wage_arrears_status"), LABOR_WAGE_ARREARS_STATUSES),
        "wage_arrears_amount_or_months": _normalize_text(labor_source.get("wage_arrears_amount_or_months")),
        "overtime_dispute": _normalize_enum(labor_source.get("overtime_dispute"), LABOR_OVERTIME_DISPUTES),
    }
    profile["last_updated_at"] = source.get("last_updated_at")
    profile["field_sources"] = {
        field: src
        for field, src in field_sources.items()
        if field in FIELD_LABELS and src in {"user_edit", "query_extract"}
    }
    return finalize_case_profile(profile)


def finalize_case_profile(profile: Dict[str, Any]) -> Dict[str, Any]:
    normalized = deepcopy(create_empty_case_profile())
    normalized.update(
        {
            "version": 1,
            "matter_type": profile.get("matter_type"),
            "incident_time": profile.get("incident_time"),
            "incident_region": profile.get("incident_region"),
            "user_role": profile.get("user_role"),
            "claim_goal": profile.get("claim_goal"),
            "facts_summary": profile.get("facts_summary"),
            "last_updated_at": profile.get("last_updated_at"),
            "field_sources": deepcopy(profile.get("field_sources") or {}),
        }
    )
    labor = profile.get("labor") or {}
    normalized["labor"].update(labor)
    missing_fields = compute_missing_fields(normalized)
    normalized["missing_fields"] = missing_fields
    normalized["completeness"] = compute_case_profile_completeness(normalized, missing_fields)
    return normalized


def merge_case_profile(
    current_profile: Optional[Dict[str, Any]],
    patch: Optional[Dict[str, Any]],
    *,
    source: CaseProfileSource,
    allow_override: bool,
) -> Dict[str, Any]:
    profile = normalize_case_profile(current_profile)
    if not patch:
        return profile

    flat_patch = flatten_case_profile_patch(patch)
    updated = False
    for field_key, raw_value in flat_patch.items():
        if field_key not in FIELD_LABELS:
            continue
        if source == "query_extract" and profile["field_sources"].get(field_key) == "user_edit":
            continue
        current_value = get_case_profile_field(profile, field_key)
        normalized_value = normalize_case_profile_field(field_key, raw_value)
        if source == "query_extract" and not allow_override and _has_value(current_value):
            continue
        if current_value == normalized_value and profile["field_sources"].get(field_key) == source:
            continue
        set_case_profile_field(profile, field_key, normalized_value)
        profile["field_sources"][field_key] = source
        updated = True

    if updated:
        profile["last_updated_at"] = now_iso()
    return finalize_case_profile(profile)


def extract_case_profile_patch(query: str) -> Dict[str, Any]:
    text = (query or "").strip()
    if not text:
        return {}

    patch: Dict[str, Any] = {}
    labor_patch: Dict[str, Any] = {}

    matter_type = _extract_matter_type(text)
    if matter_type:
        patch["matter_type"] = matter_type

    incident_time = _extract_incident_time(text)
    if incident_time:
        patch["incident_time"] = incident_time

    incident_region = _extract_incident_region(text)
    if incident_region:
        patch["incident_region"] = incident_region

    user_role = _extract_user_role(text)
    if user_role:
        patch["user_role"] = user_role

    claim_goal = _extract_claim_goal(text)
    if claim_goal:
        patch["claim_goal"] = claim_goal

    employment_status = _extract_labor_employment_status(text)
    if employment_status:
        labor_patch["employment_status"] = employment_status

    contract_status = _extract_labor_contract_status(text)
    if contract_status:
        labor_patch["contract_status"] = contract_status

    salary_status = _extract_labor_salary_status(text)
    if salary_status:
        labor_patch["salary_status"] = salary_status

    dispute_stage = _extract_labor_dispute_stage(text)
    if dispute_stage:
        labor_patch["dispute_stage"] = dispute_stage

    employment_start_date = _extract_employment_start_date(text)
    if employment_start_date:
        labor_patch["employment_start_date"] = employment_start_date

    termination_date = _extract_termination_date(text)
    if termination_date:
        labor_patch["termination_date"] = termination_date

    avg_month_salary = _extract_avg_month_salary(text)
    if avg_month_salary:
        labor_patch["avg_month_salary"] = avg_month_salary

    termination_reason = _extract_termination_reason(text)
    if termination_reason:
        labor_patch["termination_reason"] = termination_reason

    social_insurance_status = _extract_social_insurance_status(text)
    if social_insurance_status:
        labor_patch["social_insurance_status"] = social_insurance_status

    wage_arrears_status = _extract_wage_arrears_status(text)
    if wage_arrears_status:
        labor_patch["wage_arrears_status"] = wage_arrears_status

    wage_arrears_amount_or_months = _extract_wage_arrears_amount_or_months(text)
    if wage_arrears_amount_or_months:
        labor_patch["wage_arrears_amount_or_months"] = wage_arrears_amount_or_months

    overtime_dispute = _extract_overtime_dispute(text)
    if overtime_dispute:
        labor_patch["overtime_dispute"] = overtime_dispute

    if labor_patch:
        patch["labor"] = labor_patch
    return patch


def serialize_case_profile_for_prompt(profile: Optional[Dict[str, Any]]) -> str:
    normalized = normalize_case_profile(profile)
    if normalized["completeness"] == "empty":
        return ""

    matter_type_label = {
        "labor": "劳动争议",
        "contract": "合同纠纷",
        "loan": "借贷纠纷",
        "marriage": "婚姻家事",
        "tort": "侵权纠纷",
        "other": "其他纠纷",
    }
    employment_status_label = {
        "dismissed": "已被辞退/解除",
        "resigned": "已离职/辞职",
        "employed": "仍在职",
    }
    contract_status_label = {
        "unsigned": "未签劳动合同",
        "signed": "已签劳动合同",
        "unknown": "合同情况待确认",
    }
    salary_status_label = {
        "owed": "存在欠薪/拖欠工资",
        "normal": "工资已正常发放",
        "unknown": "工资状态待确认",
    }
    dispute_stage_label = {
        "negotiation": "仍在协商阶段",
        "complaint": "已投诉/准备投诉",
        "arbitration": "已仲裁/准备仲裁",
        "litigation": "已诉讼/准备起诉",
        "unknown": "维权阶段待确认",
    }

    lines: List[str] = []
    if normalized.get("matter_type"):
        lines.append(f"纠纷类型: {matter_type_label.get(normalized['matter_type'], normalized['matter_type'])}")
    if normalized.get("incident_time"):
        lines.append(f"发生时间: {normalized['incident_time']}")
    if normalized.get("incident_region"):
        lines.append(f"发生地区: {normalized['incident_region']}")
    if normalized.get("user_role"):
        lines.append(f"身份角色: {normalized['user_role']}")
    if normalized.get("claim_goal"):
        lines.append(f"核心诉求: {normalized['claim_goal']}")
    if normalized.get("facts_summary"):
        lines.append(f"案情简述: {normalized['facts_summary']}")

    labor = normalized.get("labor") or {}
    if labor.get("employment_status"):
        lines.append(f"当前状态: {employment_status_label.get(labor['employment_status'], labor['employment_status'])}")
    if labor.get("contract_status"):
        lines.append(f"合同情况: {contract_status_label.get(labor['contract_status'], labor['contract_status'])}")
    if labor.get("salary_status"):
        lines.append(f"工资状态: {salary_status_label.get(labor['salary_status'], labor['salary_status'])}")
    if labor.get("dispute_stage"):
        lines.append(f"维权阶段: {dispute_stage_label.get(labor['dispute_stage'], labor['dispute_stage'])}")
    if labor.get("employment_start_date"):
        lines.append(f"入职时间: {labor['employment_start_date']}")
    if labor.get("termination_date"):
        lines.append(f"解除/离职时间: {labor['termination_date']}")
    if labor.get("avg_month_salary"):
        lines.append(f"月平均工资: {labor['avg_month_salary']}")
    if labor.get("termination_reason"):
        lines.append(f"解除/辞退原因: {labor['termination_reason']}")
    if labor.get("social_insurance_status"):
        lines.append(f"社保情况: {labor['social_insurance_status']}")
    if labor.get("wage_arrears_status"):
        lines.append(f"欠薪情况: {labor['wage_arrears_status']}")
    if labor.get("wage_arrears_amount_or_months"):
        lines.append(f"欠薪金额/月份: {labor['wage_arrears_amount_or_months']}")
    if labor.get("overtime_dispute"):
        lines.append(f"加班费争议: {labor['overtime_dispute']}")

    return "\n".join(lines)


def flatten_case_profile_patch(patch: Dict[str, Any]) -> Dict[str, Any]:
    flat_patch: Dict[str, Any] = {}
    for field in ("matter_type", "incident_time", "incident_region", "user_role", "claim_goal", "facts_summary"):
        if field in patch:
            flat_patch[field] = patch.get(field)
    labor = patch.get("labor")
    if isinstance(labor, dict):
        for key in (
            "employment_status",
            "contract_status",
            "salary_status",
            "dispute_stage",
            "employment_start_date",
            "termination_date",
            "avg_month_salary",
            "termination_reason",
            "social_insurance_status",
            "wage_arrears_status",
            "wage_arrears_amount_or_months",
            "overtime_dispute",
        ):
            if key in labor:
                flat_patch[f"labor.{key}"] = labor.get(key)
    return flat_patch


def get_case_profile_field(profile: Dict[str, Any], field_key: str) -> Any:
    if field_key.startswith("labor."):
        return (profile.get("labor") or {}).get(field_key.split(".", 1)[1])
    return profile.get(field_key)


def set_case_profile_field(profile: Dict[str, Any], field_key: str, value: Any) -> None:
    if field_key.startswith("labor."):
        labor = profile.setdefault("labor", {})
        labor[field_key.split(".", 1)[1]] = value
        return
    profile[field_key] = value


def normalize_case_profile_field(field_key: str, value: Any) -> Any:
    if field_key == "matter_type":
        return _normalize_enum(value, MATTER_TYPES)
    if field_key in {"incident_time", "incident_region", "user_role", "claim_goal", "facts_summary"}:
        return _normalize_text(value)
    if field_key == "labor.employment_status":
        return _normalize_enum(value, LABOR_EMPLOYMENT_STATUSES)
    if field_key == "labor.contract_status":
        return _normalize_enum(value, LABOR_CONTRACT_STATUSES)
    if field_key == "labor.salary_status":
        return _normalize_enum(value, LABOR_SALARY_STATUSES)
    if field_key == "labor.dispute_stage":
        return _normalize_enum(value, LABOR_DISPUTE_STAGES)
    if field_key in {
        "labor.employment_start_date",
        "labor.termination_date",
        "labor.avg_month_salary",
        "labor.termination_reason",
        "labor.wage_arrears_amount_or_months",
    }:
        return _normalize_text(value)
    if field_key == "labor.social_insurance_status":
        return _normalize_enum(value, LABOR_SOCIAL_INSURANCE_STATUSES)
    if field_key == "labor.wage_arrears_status":
        return _normalize_enum(value, LABOR_WAGE_ARREARS_STATUSES)
    if field_key == "labor.overtime_dispute":
        return _normalize_enum(value, LABOR_OVERTIME_DISPUTES)
    return value


def compute_missing_fields(profile: Dict[str, Any]) -> List[str]:
    required_fields = list(GENERAL_REQUIRED_FIELDS)
    if profile.get("matter_type") == "labor":
        required_fields.extend(LABOR_REQUIRED_FIELDS)
    return [field_key for field_key in required_fields if not _has_value(get_case_profile_field(profile, field_key))]


def compute_case_profile_completeness(profile: Dict[str, Any], missing_fields: Optional[List[str]] = None) -> CaseProfileCompleteness:
    tracked_values = [
        profile.get("matter_type"),
        profile.get("incident_time"),
        profile.get("incident_region"),
        profile.get("user_role"),
        profile.get("claim_goal"),
        profile.get("facts_summary"),
        (profile.get("labor") or {}).get("employment_status"),
        (profile.get("labor") or {}).get("contract_status"),
        (profile.get("labor") or {}).get("salary_status"),
        (profile.get("labor") or {}).get("dispute_stage"),
        (profile.get("labor") or {}).get("employment_start_date"),
        (profile.get("labor") or {}).get("termination_date"),
        (profile.get("labor") or {}).get("avg_month_salary"),
        (profile.get("labor") or {}).get("termination_reason"),
        (profile.get("labor") or {}).get("social_insurance_status"),
        (profile.get("labor") or {}).get("wage_arrears_status"),
        (profile.get("labor") or {}).get("wage_arrears_amount_or_months"),
        (profile.get("labor") or {}).get("overtime_dispute"),
    ]
    if not any(_has_value(value) for value in tracked_values):
        return "empty"
    if not (missing_fields if missing_fields is not None else compute_missing_fields(profile)):
        return "ready"
    return "partial"


def build_follow_up_fields(profile: Optional[Dict[str, Any]]) -> List[str]:
    return list(normalize_case_profile(profile).get("missing_fields") or [])


def get_case_profile_summary(profile: Optional[Dict[str, Any]]) -> str:
    return serialize_case_profile_for_prompt(profile)


def _extract_matter_type(text: str) -> Optional[str]:
    if any(keyword in text for keyword in ("辞退", "裁员", "开除", "欠薪", "工资", "劳动合同", "社保", "加班", "工伤", "入职", "离职")):
        return "labor"
    if any(keyword in text for keyword in ("合同", "违约")):
        return "contract"
    if any(keyword in text for keyword in ("借款", "借钱", "欠钱", "还钱")):
        return "loan"
    if any(keyword in text for keyword in ("离婚", "抚养", "夫妻")):
        return "marriage"
    if any(keyword in text for keyword in ("侵权", "赔礼道歉", "人身损害")):
        return "tort"
    return None


def _extract_incident_time(text: str) -> Optional[str]:
    for pattern in TIME_PATTERNS:
        match = pattern.search(text)
        if match:
            return match.group(0)
    return None


def _extract_incident_region(text: str) -> Optional[str]:
    province_match = re.search(PROVINCE_PATTERN + r"(?:省|市|自治区)?", text)
    city_match = re.search(CITY_PATTERN + r"(?:市)?", text)
    if province_match and city_match:
        province = province_match.group(0)
        city = city_match.group(0)
        if province in city:
            return city
        return f"{province}{city}"
    if city_match:
        return city_match.group(0)
    if province_match:
        return province_match.group(0)
    return None


def _extract_user_role(text: str) -> Optional[str]:
    if any(keyword in text for keyword in ("我是公司", "我们公司", "单位想", "用人单位")):
        return "用人单位"
    if "我是劳动者" in text:
        return "劳动者"
    if any(keyword in text for keyword in ("我被", "入职", "上班", "打工", "辞退", "裁员", "欠薪", "没签合同", "未签合同")):
        return "劳动者"
    return None


def _extract_claim_goal(text: str) -> Optional[str]:
    if any(keyword in text for keyword in ("赔偿", "补偿")):
        return "申请赔偿/补偿"
    if "仲裁" in text:
        return "申请劳动仲裁"
    if any(keyword in text for keyword in ("投诉", "劳动监察")):
        return "投诉维权"
    if any(keyword in text for keyword in ("起诉", "诉讼")):
        return "提起诉讼"
    if any(keyword in text for keyword in ("维权", "怎么办", "怎么处理")):
        return "确认维权处理路径"
    return None


def _extract_labor_employment_status(text: str) -> Optional[str]:
    if any(keyword in text for keyword in ("辞退", "裁员", "开除", "解除劳动合同", "劝退")):
        return "dismissed"
    if any(keyword in text for keyword in ("离职", "辞职")):
        return "resigned"
    if any(keyword in text for keyword in ("在职", "还在公司", "仍在上班", "上班")):
        return "employed"
    return None


def _extract_labor_contract_status(text: str) -> Optional[str]:
    if any(keyword in text for keyword in UNSIGNED_CONTRACT_KEYWORDS):
        return "unsigned"
    if any(keyword in text for keyword in SIGNED_CONTRACT_KEYWORDS):
        return "signed"
    return None


def _extract_labor_salary_status(text: str) -> Optional[str]:
    if any(keyword in text for keyword in ("欠薪", "拖欠工资", "不发工资", "工资没发", "工资拖欠")):
        return "owed"
    if any(keyword in text for keyword in ("工资已发", "工资结清", "正常发工资")):
        return "normal"
    return None


def _extract_labor_dispute_stage(text: str) -> Optional[str]:
    if any(keyword in text for keyword in ("仲裁", "仲裁委")):
        return "arbitration"
    if any(keyword in text for keyword in ("起诉", "诉讼", "法院")):
        return "litigation"
    if any(keyword in text for keyword in ("投诉", "劳动监察")):
        return "complaint"
    if any(keyword in text for keyword in ("协商", "沟通")):
        return "negotiation"
    return None


def _normalize_text(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = " ".join(str(value).split()).strip()
    return text or None


def _normalize_enum(value: Any, allowed_values: set[str]) -> Optional[str]:
    if value is None:
        return None
    normalized = str(value).strip().lower()
    return normalized if normalized in allowed_values else None


def _has_value(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    return True


def _extract_employment_start_date(text: str) -> Optional[str]:
    keyword_first = re.search(
        r"(入职|上班|参加工作)(?:时间|于)?[:：]?\s*([0-9]{4}年[0-9]{1,2}月(?:[0-9]{1,2}日)?|[0-9]{4}-[0-9]{1,2}(?:-[0-9]{1,2})?)",
        text,
    )
    if keyword_first:
        return keyword_first.group(2)
    date_first = re.search(
        r"([0-9]{4}年[0-9]{1,2}月(?:[0-9]{1,2}日)?|[0-9]{4}-[0-9]{1,2}(?:-[0-9]{1,2})?).{0,4}?(入职|上班|参加工作)",
        text,
    )
    if date_first:
        return date_first.group(1)
    return None


def _extract_termination_date(text: str) -> Optional[str]:
    keyword_first = re.search(
        r"(辞退|解除|离职|裁员)(?:时间|于)?[:：]?\s*([0-9]{4}年[0-9]{1,2}月(?:[0-9]{1,2}日)?|[0-9]{4}-[0-9]{1,2}(?:-[0-9]{1,2})?)",
        text,
    )
    if keyword_first:
        return keyword_first.group(2)
    date_first = re.search(
        r"([0-9]{4}年[0-9]{1,2}月(?:[0-9]{1,2}日)?|[0-9]{4}-[0-9]{1,2}(?:-[0-9]{1,2})?).{0,4}?(辞退|解除|离职|裁员)",
        text,
    )
    if date_first:
        return date_first.group(1)
    return None


def _extract_avg_month_salary(text: str) -> Optional[str]:
    match = re.search(r"(月工资|每月工资|平均工资|月均工资|工资)(?:是|为|大概|约)?\s*([0-9]+(?:\.[0-9]+)?)\s*元?", text)
    if match:
        return match.group(2)
    return None


def _extract_termination_reason(text: str) -> Optional[str]:
    if "裁员" in text:
        return "裁员"
    if "违纪" in text:
        return "违纪解除"
    if "不能胜任" in text:
        return "不能胜任工作"
    if any(keyword in text for keyword in ("辞退", "解除", "开除")):
        return "单位提出解除/辞退"
    return None


def _extract_social_insurance_status(text: str) -> Optional[str]:
    if any(
        keyword in text
        for keyword in ("没交社保", "未交社保", "没缴社保", "未缴社保", "没给我交社保", "没给他交社保", "没给员工交社保")
    ):
        return "unpaid"
    if any(keyword in text for keyword in ("社保只交了", "社保少交", "社保没按基数")):
        return "partial"
    if any(keyword in text for keyword in ("正常交社保", "已交社保", "社保正常")):
        return "paid"
    return None


def _extract_wage_arrears_status(text: str) -> Optional[str]:
    if any(keyword in text for keyword in ("欠薪", "拖欠工资", "工资没发", "工资未发")):
        return "owed"
    if any(keyword in text for keyword in ("工资正常", "工资都发了")):
        return "none"
    return None


def _extract_wage_arrears_amount_or_months(text: str) -> Optional[str]:
    amount_match = re.search(r"(欠薪|拖欠工资).{0,8}?([0-9]+(?:\.[0-9]+)?)\s*元", text)
    if amount_match:
        return amount_match.group(2)
    month_match = re.search(r"(欠薪|拖欠工资).{0,8}?([0-9]+)个?月", text)
    if month_match:
        return f"{month_match.group(2)}个月"
    chinese_month_match = re.search(r"(欠薪|拖欠工资).{0,8}?([一二两三四五六七八九十]+)个?月", text)
    if chinese_month_match:
        return f"{chinese_month_match.group(2)}个月"
    return None


def _extract_overtime_dispute(text: str) -> Optional[str]:
    if any(keyword in text for keyword in ("加班费", "加班不给钱", "长期加班")):
        return "yes"
    if any(keyword in text for keyword in ("没有加班", "不存在加班")):
        return "no"
    return None

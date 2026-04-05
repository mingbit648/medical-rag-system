from __future__ import annotations

from html import escape
from io import BytesIO
from typing import Any, Dict, Iterable, List, Literal, Optional, Sequence

ArtifactType = Literal["consultation_memo", "evidence_directory", "arbitration_application"]
EvidenceStatus = Literal["missing", "ready", "weak", "not_applicable"]

ARTIFACT_LABELS: Dict[str, str] = {
    "consultation_memo": "咨询纪要",
    "evidence_directory": "证据目录",
    "arbitration_application": "劳动仲裁申请书草稿",
}

EVIDENCE_STATUS_LABELS: Dict[str, str] = {
    "missing": "待补材料",
    "ready": "已具备",
    "weak": "证据薄弱",
    "not_applicable": "暂不适用",
}

CASE_SUMMARY_DEFAULTS = {
    "case_title": None,
    "claimant_name": None,
    "respondent_name": None,
    "notes": None,
}


def normalize_case_summary(summary: Optional[Dict[str, Any]]) -> Dict[str, Optional[str]]:
    payload = dict(CASE_SUMMARY_DEFAULTS)
    source = summary or {}
    for key in payload:
        value = source.get(key)
        if value is None:
            continue
        text = " ".join(str(value).split()).strip()
        payload[key] = text or None
    return payload


def merge_claim_items(existing_items: Sequence[Dict[str, Any]] | None, generated_items: Sequence[Dict[str, Any]] | None) -> List[Dict[str, Any]]:
    existing_map = {
        _claim_signature(item): dict(item)
        for item in (existing_items or [])
        if _claim_signature(item)
    }
    merged: List[Dict[str, Any]] = []
    for index, generated in enumerate(generated_items or []):
        signature = _claim_signature(generated)
        previous = existing_map.get(signature, {})
        item = dict(generated)
        item["note"] = _normalize_optional_text(previous.get("note"))
        item["sort_order"] = index
        merged.append(item)
    return merged


def apply_claim_item_updates(claim_items: Sequence[Dict[str, Any]], updates: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    updates_by_type = {
        str(item.get("claim_type") or "").strip(): item
        for item in updates
        if str(item.get("claim_type") or "").strip()
    }
    merged: List[Dict[str, Any]] = []
    for item in claim_items:
        claim_type = str(item.get("claim_type") or "").strip()
        patch = updates_by_type.get(claim_type, {})
        next_item = dict(item)
        if "note" in patch:
            next_item["note"] = _normalize_optional_text(patch.get("note"))
        merged.append(next_item)
    return merged


def merge_evidence_items(existing_items: Sequence[Dict[str, Any]] | None, generated_items: Sequence[Dict[str, Any]] | None) -> List[Dict[str, Any]]:
    existing_map = {
        _evidence_signature(item): dict(item)
        for item in (existing_items or [])
        if _evidence_signature(item)
    }
    merged: List[Dict[str, Any]] = []
    for index, generated in enumerate(generated_items or []):
        signature = _evidence_signature(generated)
        previous = existing_map.get(signature, {})
        item = dict(generated)
        if previous.get("evidence_item_id"):
            item["evidence_item_id"] = previous["evidence_item_id"]
        item["status"] = _normalize_evidence_status(previous.get("status") or generated.get("status"))
        item["note"] = _normalize_optional_text(previous.get("note"))
        item["sort_order"] = index
        merged.append(item)
    return merged


def apply_evidence_item_updates(evidence_items: Sequence[Dict[str, Any]], updates: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    updates_by_id = {
        str(item.get("evidence_item_id") or "").strip(): item
        for item in updates
        if str(item.get("evidence_item_id") or "").strip()
    }
    merged: List[Dict[str, Any]] = []
    for item in evidence_items:
        evidence_id = str(item.get("evidence_item_id") or "").strip()
        patch = updates_by_id.get(evidence_id, {})
        next_item = dict(item)
        if "status" in patch:
            next_item["status"] = _normalize_evidence_status(patch.get("status"))
        if "note" in patch:
            next_item["note"] = _normalize_optional_text(patch.get("note"))
        merged.append(next_item)
    return merged


def build_artifact_content(
    artifact_type: ArtifactType,
    *,
    session_title: str,
    case_profile: Optional[Dict[str, Any]],
    workflow: Optional[Dict[str, Any]],
    claim_items: Sequence[Dict[str, Any]],
    evidence_items: Sequence[Dict[str, Any]],
    summary: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    normalized_summary = normalize_case_summary(summary)
    profile = case_profile or {}
    workflow_payload = workflow or {}
    if artifact_type == "consultation_memo":
        title = f"{normalized_summary.get('case_title') or session_title or ARTIFACT_LABELS[artifact_type]} - 咨询纪要"
        sections = _build_consultation_sections(profile, workflow_payload, claim_items, evidence_items, normalized_summary)
    elif artifact_type == "evidence_directory":
        title = f"{normalized_summary.get('case_title') or session_title or ARTIFACT_LABELS[artifact_type]} - 证据目录"
        sections = _build_evidence_directory_sections(profile, workflow_payload, claim_items, evidence_items, normalized_summary)
    elif artifact_type == "arbitration_application":
        title = f"{normalized_summary.get('case_title') or session_title or ARTIFACT_LABELS[artifact_type]} - 劳动仲裁申请书草稿"
        sections = _build_arbitration_sections(profile, workflow_payload, claim_items, evidence_items, normalized_summary)
    else:
        raise ValueError("不支持的产物类型")

    plain_text = render_sections_as_text(title, sections)
    html = render_sections_as_html(title, sections)
    return {
        "artifact_type": artifact_type,
        "title": title,
        "sections": sections,
        "plain_text": plain_text,
        "html": html,
    }


def render_sections_as_text(title: str, sections: Sequence[Dict[str, Any]]) -> str:
    parts = [str(title or "").strip()]
    for section in sections:
        parts.append("")
        parts.append(str(section.get("title") or "未命名章节"))
        parts.append(str(section.get("body") or "待补充"))
    return "\n".join(part for part in parts if part is not None).strip()


def render_sections_as_html(title: str, sections: Sequence[Dict[str, Any]]) -> str:
    blocks = [
        "<!doctype html>",
        "<html lang=\"zh-CN\">",
        "<head>",
        "<meta charset=\"utf-8\" />",
        f"<title>{escape(title)}</title>",
        "<style>",
        "body{font-family:'Microsoft YaHei',sans-serif;line-height:1.75;padding:32px;color:#111;}",
        "h1{font-size:28px;margin-bottom:24px;}",
        "h2{font-size:20px;margin:24px 0 12px;}",
        "p{margin:0 0 12px;white-space:pre-wrap;}",
        "</style>",
        "</head>",
        "<body>",
        f"<h1>{escape(title)}</h1>",
    ]
    for section in sections:
        blocks.append(f"<h2>{escape(str(section.get('title') or '未命名章节'))}</h2>")
        blocks.append(f"<p>{escape(str(section.get('body') or '待补充'))}</p>")
    blocks.extend(["</body>", "</html>"])
    return "".join(blocks)


def build_docx_bytes(title: str, sections: Sequence[Dict[str, Any]]) -> bytes:
    try:
        from docx import Document
    except ImportError as exc:  # pragma: no cover - 依赖存在时由集成测试覆盖
        raise RuntimeError("未安装 python-docx，暂时无法导出 DOCX") from exc

    document = Document()
    document.add_heading(title, 0)
    for section in sections:
        document.add_heading(str(section.get("title") or "未命名章节"), level=1)
        for paragraph in str(section.get("body") or "待补充").splitlines() or ["待补充"]:
            document.add_paragraph(paragraph or "")
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def artifact_file_extension(export_format: str) -> str:
    if export_format == "docx":
        return "docx"
    if export_format == "html":
        return "html"
    return "txt"


def sanitize_filename(name: str) -> str:
    text = "".join(ch if ch not in '\\/:*?"<>|' else "_" for ch in (name or "").strip())
    return text or "artifact"


def build_artifact_summary_rows(items: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    summaries: List[Dict[str, Any]] = []
    for item in items:
        content = item.get("content_json") or {}
        plain_text = content.get("plain_text") or render_sections_as_text(item.get("title") or "", content.get("sections") or [])
        summaries.append(
            {
                "artifact_id": item.get("artifact_id"),
                "artifact_type": item.get("artifact_type"),
                "artifact_type_label": ARTIFACT_LABELS.get(item.get("artifact_type"), item.get("artifact_type")),
                "title": item.get("title"),
                "status": item.get("status"),
                "version": item.get("version"),
                "source_artifact_id": item.get("source_artifact_id"),
                "preview": plain_text[:200],
                "created_at": item.get("created_at"),
                "updated_at": item.get("updated_at"),
            }
        )
    return summaries


def _claim_signature(item: Dict[str, Any]) -> str:
    return str(item.get("claim_type") or item.get("title") or "").strip()


def _evidence_signature(item: Dict[str, Any]) -> str:
    return f"{str(item.get('issue_code') or '').strip()}::{str(item.get('title') or '').strip()}"


def _normalize_optional_text(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = " ".join(str(value).split()).strip()
    return text or None


def _normalize_evidence_status(value: Any) -> EvidenceStatus:
    normalized = str(value or "missing").strip().lower()
    if normalized in {"missing", "ready", "weak", "not_applicable"}:
        return normalized  # type: ignore[return-value]
    return "missing"


def _build_consultation_sections(
    profile: Dict[str, Any],
    workflow: Dict[str, Any],
    claim_items: Sequence[Dict[str, Any]],
    evidence_items: Sequence[Dict[str, Any]],
    summary: Dict[str, Optional[str]],
) -> List[Dict[str, str]]:
    compensation_summary = workflow.get("compensation_summary") or {}
    action_plan = workflow.get("action_plan") or []
    sections = [
        {
            "id": "facts",
            "title": "案情摘要",
            "body": _build_case_facts_text(profile, summary) or "待补充案情事实。",
        },
        {
            "id": "issues",
            "title": "争议焦点",
            "body": "、".join(workflow.get("identified_issues") or []) or "待补充争议焦点。",
        },
        {
            "id": "basis",
            "title": "法律依据与判断",
            "body": _build_claim_reasoning_text(claim_items, compensation_summary) or "待结合劳动关系、解除原因和工资情况继续核验。",
        },
        {
            "id": "claims",
            "title": "建议主张事项",
            "body": _build_claim_list_text(claim_items) or "当前暂无明确主张事项。",
        },
        {
            "id": "evidence",
            "title": "建议准备的证据",
            "body": _build_evidence_status_text(evidence_items, include_purpose=True) or "待补充证据矩阵。",
        },
        {
            "id": "next_steps",
            "title": "下一步路径",
            "body": _format_list_lines(
                [f"{index}. {item.get('title')}：{item.get('detail')}" for index, item in enumerate(action_plan, start=1)]
            )
            or "先补充核心事实，再决定是否投诉、仲裁或继续协商。",
        },
        {
            "id": "risk",
            "title": "风险提示",
            "body": "本产物为劳动争议演示版辅助材料，不构成正式法律意见，提交前需人工复核事实、证据和当地规则。",
        },
    ]
    return sections


def _build_evidence_directory_sections(
    profile: Dict[str, Any],
    workflow: Dict[str, Any],
    claim_items: Sequence[Dict[str, Any]],
    evidence_items: Sequence[Dict[str, Any]],
    summary: Dict[str, Optional[str]],
) -> List[Dict[str, str]]:
    return [
        {
            "id": "overview",
            "title": "案件概况",
            "body": _build_case_facts_text(profile, summary) or "待补充案件概况。",
        },
        {
            "id": "ready",
            "title": EVIDENCE_STATUS_LABELS["ready"],
            "body": _build_filtered_evidence_text(evidence_items, "ready"),
        },
        {
            "id": "weak",
            "title": EVIDENCE_STATUS_LABELS["weak"],
            "body": _build_filtered_evidence_text(evidence_items, "weak"),
        },
        {
            "id": "missing",
            "title": EVIDENCE_STATUS_LABELS["missing"],
            "body": _build_filtered_evidence_text(evidence_items, "missing"),
        },
        {
            "id": "not_applicable",
            "title": EVIDENCE_STATUS_LABELS["not_applicable"],
            "body": _build_filtered_evidence_text(evidence_items, "not_applicable"),
        },
        {
            "id": "risk",
            "title": "使用说明",
            "body": "证据目录用于梳理举证进度，不等于正式证据清单。提交仲裁或诉讼前，请补充原件、来源、时间线和证明目的。",
        },
    ]


def _build_arbitration_sections(
    profile: Dict[str, Any],
    workflow: Dict[str, Any],
    claim_items: Sequence[Dict[str, Any]],
    evidence_items: Sequence[Dict[str, Any]],
    summary: Dict[str, Optional[str]],
) -> List[Dict[str, str]]:
    claimant = summary.get("claimant_name") or "待补充（申请人姓名）"
    respondent = summary.get("respondent_name") or "待补充（被申请人单位名称）"
    consultation_summary = workflow.get("consultation_summary") or ""
    return [
        {
            "id": "parties",
            "title": "当事人信息",
            "body": f"申请人：{claimant}\n被申请人：{respondent}\n备注：其余身份信息、地址、联系方式请提交前补齐。",
        },
        {
            "id": "requests",
            "title": "仲裁请求",
            "body": _build_claim_list_text(claim_items, numbered=True) or "1. 待补充具体仲裁请求事项。",
        },
        {
            "id": "facts",
            "title": "事实与理由",
            "body": consultation_summary or _build_case_facts_text(profile, summary) or "待补充事实经过、劳动关系建立与争议发生过程。",
        },
        {
            "id": "evidence",
            "title": "证据目录",
            "body": _build_evidence_status_text(evidence_items, include_purpose=True) or "待补充证据目录。",
        },
        {
            "id": "closing",
            "title": "结尾与风险提示",
            "body": "以上内容为草稿模板，正式提交前需核对请求事项、金额、被申请人主体、管辖地和证据编号；本草稿不构成正式法律意见。",
        },
    ]


def _build_case_facts_text(profile: Dict[str, Any], summary: Dict[str, Optional[str]]) -> str:
    facts: List[str] = []
    if summary.get("notes"):
        facts.append(f"工作台备注：{summary['notes']}")
    if profile.get("incident_region"):
        facts.append(f"发生地区：{profile['incident_region']}")
    if profile.get("incident_time"):
        facts.append(f"发生时间：{profile['incident_time']}")
    if profile.get("claim_goal"):
        facts.append(f"核心诉求：{profile['claim_goal']}")
    if profile.get("facts_summary"):
        facts.append(f"案情简述：{profile['facts_summary']}")
    labor = profile.get("labor") or {}
    if labor.get("employment_start_date"):
        facts.append(f"入职时间：{labor['employment_start_date']}")
    if labor.get("termination_date"):
        facts.append(f"解除/离职时间：{labor['termination_date']}")
    if labor.get("avg_month_salary"):
        facts.append(f"月平均工资：{labor['avg_month_salary']}")
    if labor.get("termination_reason"):
        facts.append(f"解除原因：{labor['termination_reason']}")
    return "\n".join(facts)


def _build_claim_reasoning_text(claim_items: Sequence[Dict[str, Any]], compensation_summary: Dict[str, Any]) -> str:
    lines: List[str] = []
    for item in claim_items:
        sentence = f"{item.get('title')}：{item.get('reasoning') or '需结合事实继续判断。'}"
        if item.get("formula"):
            sentence += f" 规则测算：{item['formula']}。"
        if item.get("estimated_amount") is not None:
            sentence += f" 预计金额：{item['estimated_amount']} 元。"
        if item.get("note"):
            sentence += f" 备注：{item['note']}。"
        lines.append(sentence)
    if not lines and compensation_summary.get("caution"):
        lines.append(str(compensation_summary["caution"]))
    return "\n".join(lines)


def _build_claim_list_text(claim_items: Sequence[Dict[str, Any]], *, numbered: bool = False) -> str:
    lines: List[str] = []
    for index, item in enumerate(claim_items, start=1):
        prefix = f"{index}. " if numbered else "- "
        parts = [str(item.get("title") or "未命名主张")]
        if item.get("status") == "needs_info" and item.get("blocking_fields"):
            parts.append(f"待补事实：{', '.join(str(field) for field in item.get('blocking_fields') or [])}")
        if item.get("estimated_amount") is not None:
            parts.append(f"预计金额：{item['estimated_amount']} 元")
        if item.get("formula"):
            parts.append(f"测算：{item['formula']}")
        if item.get("note"):
            parts.append(f"备注：{item['note']}")
        lines.append(prefix + "；".join(parts))
    return "\n".join(lines)


def _build_filtered_evidence_text(evidence_items: Sequence[Dict[str, Any]], target_status: str) -> str:
    items = [item for item in evidence_items if item.get("status") == target_status]
    return _build_evidence_status_text(items, include_purpose=True) if items else "暂无。"


def _build_evidence_status_text(evidence_items: Sequence[Dict[str, Any]], *, include_purpose: bool) -> str:
    lines: List[str] = []
    for item in evidence_items:
        parts = [str(item.get("title") or "未命名证据项")]
        if include_purpose and item.get("purpose"):
            parts.append(f"证明目的：{item['purpose']}")
        if item.get("source_hint"):
            parts.append(f"材料提示：{item['source_hint']}")
        if item.get("note"):
            parts.append(f"备注：{item['note']}")
        lines.append("- " + "；".join(parts))
    return "\n".join(lines)


def _format_list_lines(lines: Sequence[str]) -> str:
    normalized = [str(line).strip() for line in lines if str(line).strip()]
    return "\n".join(normalized)

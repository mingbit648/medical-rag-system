"""RAG 生成模块：LLM 调用、Prompt 组装、引用构建。"""

import logging
import re
import uuid
from typing import Any, Dict, List

from app.core.case_profile import FIELD_LABELS
from app.core.chat_intent import ChatIntent, ChatResponseMode
from app.core.config import settings
from app.core.session_context import build_prompt_history

from .text_utils import DISCLAIMER, SYSTEM_PROMPT, now_iso

try:
    from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
    from langchain_core.runnables import RunnableLambda
    from langchain_openai import ChatOpenAI

    LANGCHAIN_GENERATION_AVAILABLE = True
    LANGCHAIN_GENERATION_IMPORT_ERROR: Exception | None = None
except Exception as exc:  # pragma: no cover - exercised only when dependency is absent.
    AIMessage = Any  # type: ignore[assignment]
    BaseMessage = Any  # type: ignore[assignment]
    HumanMessage = Any  # type: ignore[assignment]
    SystemMessage = Any  # type: ignore[assignment]
    StrOutputParser = None
    ChatPromptTemplate = None
    MessagesPlaceholder = None
    RunnableLambda = None
    ChatOpenAI = None
    LANGCHAIN_GENERATION_AVAILABLE = False
    LANGCHAIN_GENERATION_IMPORT_ERROR = exc

logger = logging.getLogger(__name__)

LEGAL_EXAMPLE_QUESTIONS = [
    "未签劳动合同怎么维权？",
    "被辞退可以要求哪些赔偿？",
    "欠薪怎么投诉？",
]
REFERENCE_MARKER_RE = re.compile(r"\[(\d+)\]")


def build_workflow_answer_prefix(workflow_payload: Dict[str, Any] | None) -> str:
    if not workflow_payload:
        return ""

    sections: List[str] = []
    stage = workflow_payload.get("workflow_stage")
    stage_labels = {
        "intake": "案情接收",
        "clarify": "补充信息",
        "issue_identification": "争议识别",
        "compensation_estimate": "赔偿测算",
        "evidence_checklist": "证据梳理",
        "action_plan": "维权路径",
        "summary": "咨询纪要",
    }
    if stage:
        sections.append(f"## 当前阶段\n{stage_labels.get(stage, stage)}")

    identified_issues = workflow_payload.get("identified_issues") or []
    if identified_issues:
        sections.append("## 争议焦点\n- " + "\n- ".join(str(item) for item in identified_issues))

    compensation_summary = workflow_payload.get("compensation_summary") or {}
    compensation_items = compensation_summary.get("items") or []
    if compensation_items:
        lines = []
        for item in compensation_items:
            suffix = f"，预计金额 {item['amount']} 元" if item.get("amount") else ""
            lines.append(f"- {item.get('title')}: {item.get('formula') or '待补充'}{suffix}")
        if compensation_summary.get("caution"):
            lines.append(f"- 说明：{compensation_summary['caution']}")
        sections.append("## 规则测算\n" + "\n".join(lines))

    evidence_checklist = workflow_payload.get("evidence_checklist") or []
    if evidence_checklist:
        sections.append(
            "## 建议准备的证据\n"
            + "\n".join(f"- {item.get('title')}: {item.get('detail')}" for item in evidence_checklist[:5])
        )

    action_plan = workflow_payload.get("action_plan") or []
    if action_plan:
        sections.append(
            "## 下一步维权路径\n"
            + "\n".join(f"- {item.get('title')}: {item.get('detail')}" for item in action_plan[:4])
        )

    consultation_summary = workflow_payload.get("consultation_summary")
    if consultation_summary:
        sections.append(f"## 咨询纪要\n{consultation_summary}")

    return "\n\n".join(sections)


def compose_workflow_answer(answer: str, workflow_payload: Dict[str, Any] | None) -> str:
    prefix = build_workflow_answer_prefix(workflow_payload)
    if not prefix:
        return answer
    if not answer:
        return prefix
    return f"{prefix}\n\n## 法律分析\n{answer}"


def make_citation(repo, hit: Dict[str, Any], persist: bool = True, message_id: str | None = None) -> Dict[str, Any]:
    doc = repo.get_document(hit["doc_id"], include_text=False)
    if doc is None:
        raise KeyError("引用对应文档不存在")

    citation_id = f"c_{uuid.uuid4().hex[:10]}"
    data = {
        "citation_id": citation_id,
        "chunk_id": hit["chunk_id"],
        "doc_id": hit["doc_id"],
        "source": {
            "title": doc["title"],
            "url_or_file": doc["source_url"] or doc.get("original_file_name") or doc["file_name"],
        },
        "location": {
            "page": hit.get("page_start"),
            "section": hit.get("section"),
            "article_no": hit.get("article_no"),
        },
        "snippet": hit["chunk_text"][:260],
        "scores": {
            "bm25": round(float(hit["bm25"]), 4),
            "vector": round(float(hit["vector"]), 4),
            "rrf": round(float(hit["rrf"]), 6),
            "rerank": round(float(hit["rerank"]), 4),
        },
    }
    if persist:
        repo.save_citation(citation_id, hit["chunk_id"], hit["doc_id"], data, now_iso(), message_id=message_id)
    return data


def history_for_prompt(
    history_messages: List[Dict[str, Any]],
    *,
    summary_text: str = "",
    case_profile_summary: str = "",
) -> List[Dict[str, str]]:
    if not history_messages:
        return build_prompt_history(
            summary_text,
            [],
            recent_limit=settings.HISTORY_PROMPT_MESSAGES,
            case_profile_summary=case_profile_summary,
        )
    return build_prompt_history(
        summary_text,
        history_messages,
        recent_limit=settings.HISTORY_PROMPT_MESSAGES,
        case_profile_summary=case_profile_summary,
    )


def build_evidence_text(citation_like: List[Dict[str, Any]]) -> str:
    evidence_lines = []
    for index, item in enumerate(citation_like[:8], start=1):
        source = item.get("source", {})
        title = source.get("title", "未知来源")
        snippet = item.get("snippet") or item.get("chunk_text", "")
        evidence_lines.append(f"[{index}] {title}: {snippet}")
    return "\n".join(evidence_lines)


def inspect_citation_coverage(answer: str, citation_like: List[Dict[str, Any]]) -> Dict[str, Any]:
    citation_count = len(citation_like)
    referenced_numbers = sorted({int(item.group(1)) for item in REFERENCE_MARKER_RE.finditer(answer or "")})
    valid_references = [number for number in referenced_numbers if 1 <= number <= citation_count]
    invalid_references = [number for number in referenced_numbers if number < 1 or number > citation_count]
    missing_references = [number for number in range(1, citation_count + 1) if number not in valid_references]
    return {
        "citation_count": citation_count,
        "referenced_numbers": referenced_numbers,
        "valid_references": valid_references,
        "invalid_references": invalid_references,
        "missing_references": missing_references,
        "has_any_reference": bool(referenced_numbers),
        "has_out_of_range_references": bool(invalid_references),
        "valid_reference_count": len(valid_references),
    }


def _build_follow_up_text(follow_up_fields: List[str] | None = None) -> str:
    follow_up_fields = follow_up_fields or []
    return "、".join(FIELD_LABELS.get(field, field) for field in follow_up_fields) or "案情关键事实"


def _append_missing_section(answer: str, title: str, body: str) -> str:
    normalized = answer.rstrip()
    if f"## {title}" in normalized:
        return normalized
    prefix = f"{normalized}\n\n" if normalized else ""
    return f"{prefix}## {title}\n{body}".rstrip()


def _build_reference_appendix(citation_like: List[Dict[str, Any]], coverage: Dict[str, Any]) -> str:
    if not citation_like:
        return ""
    intro = (
        "正文中存在超出引用列表范围的编号，以下清单为准："
        if coverage.get("has_out_of_range_references")
        else "以下为本次回答可核验的知识库片段，请优先结合这些材料理解上述结论："
    )
    lines = ["## 引用依据", intro]
    for index, item in enumerate(citation_like[:8], start=1):
        source = item.get("source", {})
        title = source.get("title", "未知来源")
        snippet = (item.get("snippet") or item.get("chunk_text") or "").strip()
        lines.append(f"- [{index}] {title}: {snippet[:120]}")
    return "\n".join(lines)


def finalize_legal_answer(
    answer: str,
    citation_like: List[Dict[str, Any]],
    *,
    response_mode: ChatResponseMode,
    follow_up_fields: List[str] | None = None,
) -> str:
    follow_up_text = _build_follow_up_text(follow_up_fields)
    normalized = answer.rstrip()

    if citation_like:
        normalized = _append_missing_section(
            normalized,
            "结论",
            "请先结合下方依据核验关键结论；如存在地区规则差异，以当地最新规则为准。",
        )
        normalized = _append_missing_section(
            normalized,
            "依据",
            "请优先核验正文中的引用编号；如正文未显式标注，见文末“引用依据”清单。",
        )
        normalized = _append_missing_section(
            normalized,
            "风险提示",
            "当前回答仅覆盖已检索到的知识库片段，若事实补充或规则更新，结论可能变化。",
        )
        normalized = _append_missing_section(
            normalized,
            "下一步建议",
            f"结合引用材料核验事实，并优先补充这些关键信息：{follow_up_text}。",
        )
    else:
        normalized = _append_missing_section(
            normalized,
            "结论",
            "当前只能先给出一般性法律判断，暂时不能把结论当成最终意见。",
        )
        normalized = _append_missing_section(
            normalized,
            "依据",
            f"以下判断未引用当前知识库材料，需要结合你补充的事实（{follow_up_text}）继续核验。",
        )
        normalized = _append_missing_section(
            normalized,
            "风险提示",
            "由于缺少直接证据支持，结论可能因地区规则、证据强弱和事实差异而变化。",
        )
        normalized = _append_missing_section(
            normalized,
            "下一步建议",
            f"先补充这些关键信息：{follow_up_text}；再判断应优先协商、投诉、仲裁还是诉讼。",
        )

    if response_mode == "legal_without_evidence" and "未引用当前知识库材料" not in normalized:
        normalized = f"{normalized}\n\n补充说明：以下判断未引用当前知识库材料，请结合具体事实再核实。"

    coverage = inspect_citation_coverage(normalized, citation_like)
    if citation_like and (coverage["valid_reference_count"] == 0 or coverage["has_out_of_range_references"]):
        normalized = f"{normalized}\n\n{_build_reference_appendix(citation_like, coverage)}"

    if DISCLAIMER not in normalized:
        normalized = f"{normalized}\n\n> {DISCLAIMER}"
    return normalized.rstrip()


def build_user_prompt(query: str, citation_like: List[Dict[str, Any]], follow_up_fields: List[str] | None = None) -> str:
    follow_up_text = _build_follow_up_text(follow_up_fields)
    if citation_like:
        evidence_text = build_evidence_text(citation_like)
        return (
            f"用户问题：{query}\n\n"
            "以下是当前知识库检索到的相关法律资料，请优先依据这些内容回答：\n"
            f"{evidence_text}\n\n"
            "输出要求：\n"
            "1) 必须使用 Markdown 二级标题，按“## 结论 / ## 依据 / ## 风险提示 / ## 下一步建议”输出；\n"
            "2) 有知识库依据的结论，必须使用[1][2]这类编号标注，至少在“依据”部分出现一次有效引用；\n"
            "3) 超出当前证据支持范围的内容，要明确说明只是一般性法律分析；\n"
            f"4) 若事实信息还不完整，要在“下一步建议”里提示用户优先补充：{follow_up_text}；\n"
            f"5) 结尾附上这句话：{DISCLAIMER}"
        )

    return (
        f"用户问题：{query}\n\n"
        "当前知识库没有提供可直接引用的证据，但你仍需要给出谨慎、清晰、可执行的初步判断。\n"
        "输出要求：\n"
        "1) 必须使用 Markdown 二级标题，按“## 结论 / ## 依据 / ## 风险提示 / ## 下一步建议”输出；\n"
        "2) 明确说明“以下判断未引用当前知识库材料”，结论可能因地区规则、事实细节和最新规定而变化；\n"
        "3) 不要编造具体法条编号、案例名称或确定性结论；\n"
        f"4) 优先告诉用户还需要补充哪些事实（{follow_up_text}），以及下一步可以做什么；\n"
        "5) 不要使用[1][2]这类知识库引用编号；\n"
        f"6) 结尾附上这句话：{DISCLAIMER}"
    )


def build_smalltalk_answer(query: str) -> str:
    normalized = query.strip()
    if any(keyword in normalized for keyword in ("谢谢", "多谢", "感谢")):
        opening = "不客气。"
    elif any(keyword in normalized for keyword in ("再见", "拜拜")):
        opening = "好，有需要随时再来问。"
    elif any(keyword in normalized for keyword in ("你是谁", "你能做什么", "你可以做什么", "你会什么")):
        opening = "我是一个辅助法律咨询助手。"
    else:
        opening = "你好，我在。"

    examples = "\n".join(f"{index}. {item}" for index, item in enumerate(LEGAL_EXAMPLE_QUESTIONS, start=1))
    return (
        f"{opening}我可以帮你梳理劳动争议、合同、赔偿、维权流程等常见法律问题。\n\n"
        "你可以直接这样问我：\n"
        f"{examples}\n\n"
        f"> {DISCLAIMER}"
    )


def build_clarify_answer(query: str, follow_up_fields: List[str] | None = None) -> str:
    follow_up_fields = follow_up_fields or []
    field_items = [FIELD_LABELS.get(field, field) for field in follow_up_fields[:5]]
    if not field_items:
        field_items = ["纠纷类型", "发生时间", "发生地区", "核心诉求"]
    numbered = "\n".join(f"{index}. {item}" for index, item in enumerate(field_items, start=1))
    return (
        f"你这句“{query}”信息还不够，我先不乱下结论。\n\n"
        "先把下面这些关键信息补上，我再按法律咨询的方式帮你拆解：\n"
        f"{numbered}\n\n"
        "你把这些补齐后，我会结合当前知识库和你的案情背景继续分析。\n\n"
        f"> {DISCLAIMER}"
    )


def mock_answer(query: str, citation_like: List[Dict[str, Any]], follow_up_fields: List[str] | None = None) -> str:
    follow_up_text = _build_follow_up_text((follow_up_fields or [])[:4])
    if not citation_like:
        return (
            "## 结论\n"
            f"关于“{query}”，当前只能先给你一个一般性的处理思路。\n\n"
            "## 依据\n"
            "以下判断未引用当前知识库材料，你还需要结合所在地规则、事实细节和最新规定再确认。\n\n"
            "## 风险提示\n"
            "如果事实经过、地区规则或证据材料发生变化，结论也会跟着变。\n\n"
            "## 下一步建议\n"
            f"建议优先补充这些关键信息：{follow_up_text}。把这些补齐后，再判断应优先协商、投诉、申请仲裁还是提起诉讼，会更稳。\n\n"
            f"> {DISCLAIMER}"
        )

    lines = [
        "## 结论",
        f"基于当前检索到的证据，关于“{query}”可以先参考以下处理方向。",
        "",
        "## 依据",
    ]
    for index, item in enumerate(citation_like[:3], start=1):
        snippet = item.get("snippet") or item.get("chunk_text", "")
        lines.append(f"- [{index}] {snippet[:120]}...")
    lines.extend(
        [
            "",
            "## 风险提示",
            "以上判断仍受限于当前检索到的片段范围，具体结论还要结合完整事实核验。",
            "",
            "## 下一步建议",
            f"先对照上述材料核验关键事实；如仍有缺口，继续补充这些关键信息：{follow_up_text}。",
            "",
            f"> {DISCLAIMER}",
        ]
    )
    return "\n".join(lines)


def _require_langchain_generation() -> None:
    if LANGCHAIN_GENERATION_AVAILABLE:
        return
    detail = str(LANGCHAIN_GENERATION_IMPORT_ERROR) if LANGCHAIN_GENERATION_IMPORT_ERROR is not None else "未知导入错误"
    raise RuntimeError(f"LangChain 生成依赖不可用，请先安装 backend/requirements.txt 中新增的 langchain 依赖。原始错误: {detail}")


def _to_langchain_message(message: Dict[str, str]) -> BaseMessage:
    role = (message.get("role") or "").strip().lower()
    content = message.get("content") or ""
    if role == "assistant":
        return AIMessage(content=content)
    if role == "system":
        return SystemMessage(content=content)
    return HumanMessage(content=content)


def _to_langchain_messages(messages: List[Dict[str, str]]) -> List[BaseMessage]:
    _require_langchain_generation()
    return [_to_langchain_message(message) for message in messages]


def _normalize_openai_base_url(value: str) -> str:
    normalized = (value or "").strip().rstrip("/")
    if not normalized:
        raise RuntimeError("未配置 llm base_url")
    if normalized.endswith("/chat/completions"):
        return normalized[: -len("/chat/completions")]
    if normalized.endswith("/v1"):
        return normalized
    return f"{normalized}/v1"


def _resolve_llm_runtime(llm_cfg: Dict[str, Any]) -> tuple[str, str, str]:
    provider = (llm_cfg.get("provider") or settings.LLM_PROVIDER or "mock").strip().lower()
    if provider == "siliconflow":
        api_key = (llm_cfg.get("api_key") or settings.SILICONFLOW_API_KEY or "").strip()
        if not api_key:
            raise RuntimeError("未配置 SILICONFLOW_API_KEY（或请求中的 llm.api_key）")
        base_url = _normalize_openai_base_url(llm_cfg.get("base_url") or settings.SILICONFLOW_BASE_URL)
        return provider, api_key, base_url

    api_key = (llm_cfg.get("api_key") or settings.DEEPSEEK_API_KEY or "").strip()
    if not api_key:
        raise RuntimeError("未配置 DEEPSEEK_API_KEY（或请求中的 llm.api_key）")
    base_url = _normalize_openai_base_url(llm_cfg.get("base_url") or settings.DEEPSEEK_BASE_URL)
    return provider, api_key, base_url


def build_chat_model_runnable(llm_cfg: Dict[str, Any]):
    _require_langchain_generation()
    _, api_key, base_url = _resolve_llm_runtime(llm_cfg)
    return ChatOpenAI(
        model=llm_cfg.get("model") or settings.DEFAULT_LLM_MODEL,
        api_key=api_key,
        base_url=base_url,
        temperature=llm_cfg.get("temperature", 0.2),
        timeout=settings.LLM_TIMEOUT_SECONDS,
    )


def build_answer_prompt_template():
    _require_langchain_generation()
    return ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            MessagesPlaceholder(variable_name="history"),
            ("human", "{user_prompt}"),
        ]
    )


def build_answer_prompt_payload(
    query: str,
    citation_like: List[Dict[str, Any]],
    history_messages: List[Dict[str, Any]],
    *,
    summary_text: str = "",
    case_profile_summary: str = "",
    follow_up_fields: List[str] | None = None,
) -> Dict[str, Any]:
    return {
        "history": _to_langchain_messages(
            history_for_prompt(
                history_messages,
                summary_text=summary_text,
                case_profile_summary=case_profile_summary,
            )
        ),
        "user_prompt": build_user_prompt(query, citation_like, follow_up_fields=follow_up_fields),
    }


def _build_mock_model_runnable(answer_text: str):
    _require_langchain_generation()
    return RunnableLambda(lambda _prompt: AIMessage(content=answer_text))


def _build_answer_chain(
    *,
    query: str,
    citation_like: List[Dict[str, Any]],
    llm: Dict[str, Any],
    follow_up_fields: List[str] | None = None,
):
    prompt = build_answer_prompt_template()
    provider = (llm.get("provider") or settings.LLM_PROVIDER or "mock").strip().lower()
    if provider in {"mock", "simple-local", "local"}:
        model = _build_mock_model_runnable(
            mock_answer(query, citation_like, follow_up_fields=follow_up_fields)
        )
    else:
        model = build_chat_model_runnable(llm)
    return prompt | model | StrOutputParser()


def call_openai_compatible_llm(messages: List[Dict[str, str]], llm_cfg: Dict[str, Any]) -> str:
    _require_langchain_generation()
    chain = RunnableLambda(lambda _: _to_langchain_messages(messages)) | build_chat_model_runnable(llm_cfg) | StrOutputParser()
    content = chain.invoke(None)
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("LLM 返回空内容")
    return content.strip()


async def call_openai_compatible_llm_stream(messages: List[Dict[str, str]], llm_cfg: Dict[str, Any]):
    _require_langchain_generation()
    chain = RunnableLambda(lambda _: _to_langchain_messages(messages)) | build_chat_model_runnable(llm_cfg) | StrOutputParser()
    async for chunk in chain.astream(None):
        if chunk:
            yield chunk


def generate_answer(
    query: str,
    citation_like: List[Dict[str, Any]],
    llm: Dict[str, Any],
    history_messages: List[Dict[str, Any]],
    summary_text: str = "",
    intent: ChatIntent = "legal_query",
    response_mode: ChatResponseMode = "legal_without_evidence",
    case_profile_summary: str = "",
    follow_up_fields: List[str] | None = None,
    workflow_payload: Dict[str, Any] | None = None,
) -> str:
    if intent == "smalltalk":
        return build_smalltalk_answer(query)
    if intent == "clarify":
        return build_clarify_answer(query, follow_up_fields=follow_up_fields)

    prompt_payload = build_answer_prompt_payload(
        query,
        citation_like,
        history_messages,
        summary_text=summary_text,
        case_profile_summary=case_profile_summary,
        follow_up_fields=follow_up_fields,
    )

    try:
        answer = _build_answer_chain(
            query=query,
            citation_like=citation_like,
            llm=llm,
            follow_up_fields=follow_up_fields,
        ).invoke(prompt_payload)
    except Exception as exc:
        logger.warning("真实 LLM 调用失败，降级为 mock 生成: %s", exc)
        answer = mock_answer(query, citation_like, follow_up_fields=follow_up_fields)

    answer = finalize_legal_answer(
        answer,
        citation_like,
        response_mode=response_mode,
        follow_up_fields=follow_up_fields,
    )
    return compose_workflow_answer(answer, workflow_payload)


async def generate_answer_stream(
    query: str,
    citation_like: List[Dict[str, Any]],
    llm: Dict[str, Any],
    history_messages: List[Dict[str, Any]],
    summary_text: str = "",
    intent: ChatIntent = "legal_query",
    response_mode: ChatResponseMode = "legal_without_evidence",
    case_profile_summary: str = "",
    follow_up_fields: List[str] | None = None,
    workflow_payload: Dict[str, Any] | None = None,
):
    if intent == "smalltalk":
        yield build_smalltalk_answer(query)
        return
    if intent == "clarify":
        yield build_clarify_answer(query, follow_up_fields=follow_up_fields)
        return

    prefix = build_workflow_answer_prefix(workflow_payload)
    if prefix:
        yield f"{prefix}\n\n## 法律分析\n"

    prompt_payload = build_answer_prompt_payload(
        query,
        citation_like,
        history_messages,
        summary_text=summary_text,
        case_profile_summary=case_profile_summary,
        follow_up_fields=follow_up_fields,
    )
    chain = _build_answer_chain(
        query=query,
        citation_like=citation_like,
        llm=llm,
        follow_up_fields=follow_up_fields,
    )

    try:
        answer_parts = []
        async for chunk in chain.astream(prompt_payload):
            answer_parts.append(chunk)
            yield chunk

        full_answer = "".join(answer_parts).rstrip()
        normalized_answer = finalize_legal_answer(
            full_answer,
            citation_like,
            response_mode=response_mode,
            follow_up_fields=follow_up_fields,
        )
        if normalized_answer.startswith(full_answer):
            suffix = normalized_answer[len(full_answer):]
            if suffix:
                yield suffix
    except Exception as exc:
        logger.warning("真实 LLM 流式调用失败，降级为 mock 生成: %s", exc)
        yield compose_workflow_answer(
            mock_answer(query, citation_like, follow_up_fields=follow_up_fields),
            workflow_payload,
        )

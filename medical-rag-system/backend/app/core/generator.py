"""RAG 生成模块：LLM 调用、Prompt 组装、引用构建。"""

import json
import logging
import uuid
from typing import Any, Dict, List

import httpx

from app.core.case_profile import FIELD_LABELS
from app.core.chat_intent import ChatIntent, ChatResponseMode
from app.core.config import settings
from app.core.session_context import build_prompt_history

from .text_utils import DISCLAIMER, SYSTEM_PROMPT, now_iso

logger = logging.getLogger(__name__)

LEGAL_EXAMPLE_QUESTIONS = [
    "未签劳动合同怎么维权？",
    "被辞退可以要求哪些赔偿？",
    "欠薪怎么投诉？",
]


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


def build_user_prompt(query: str, citation_like: List[Dict[str, Any]], follow_up_fields: List[str] | None = None) -> str:
    follow_up_fields = follow_up_fields or []
    follow_up_text = "、".join(FIELD_LABELS.get(field, field) for field in follow_up_fields) or "案情关键事实"
    if citation_like:
        evidence_text = build_evidence_text(citation_like)
        return (
            f"用户问题：{query}\n\n"
            "以下是当前知识库检索到的相关法律资料，请优先依据这些内容回答：\n"
            f"{evidence_text}\n\n"
            "输出要求：\n"
            "1) 先直接回答用户问题，再补充理由、风险和建议；\n"
            "2) 有知识库依据的结论，使用[1][2]这类编号标注；\n"
            "3) 超出当前证据支持范围的内容，要明确说明只是一般性法律分析；\n"
            f"4) 结尾附上这句话：{DISCLAIMER}"
        )

    return (
        f"用户问题：{query}\n\n"
        "当前知识库没有提供可直接引用的证据，但你仍需要给出谨慎、清晰、可执行的初步判断。\n"
        "输出要求：\n"
        "1) 先直接回答，再说明判断依据、风险和下一步建议；\n"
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
    follow_up_fields = follow_up_fields or []
    follow_up_text = "、".join(FIELD_LABELS.get(field, field) for field in follow_up_fields[:4]) or "案情关键事实"
    if not citation_like:
        return (
            f"关于“{query}”，我先给你一个一般性的处理思路。\n\n"
            "以下判断未引用当前知识库材料，你还需要结合所在地规则、事实细节和最新规定再确认。\n\n"
            f"建议优先补充这些关键信息：{follow_up_text}。"
            "把这些补齐后，再判断应优先协商、投诉、申请仲裁还是提起诉讼，会更稳。\n\n"
            "如果你愿意，我可以继续按你的具体案情帮你拆解下一步。\n\n"
            f"> {DISCLAIMER}"
        )

    lines = [f"基于当前检索到的证据，关于“{query}”可以先参考："]
    for index, item in enumerate(citation_like[:3], start=1):
        snippet = item.get("snippet") or item.get("chunk_text", "")
        lines.append(f"{index}. {snippet[:120]}...[{index}]")
    lines.append("")
    lines.append(f"> {DISCLAIMER}")
    return "\n".join(lines)


def call_openai_compatible_llm(messages: List[Dict[str, str]], llm_cfg: Dict[str, Any]) -> str:
    api_key = (llm_cfg.get("api_key") or settings.DEEPSEEK_API_KEY or "").strip()
    if not api_key:
        raise RuntimeError("未配置 DEEPSEEK_API_KEY（或请求中的 llm.api_key）")

    base_url = (llm_cfg.get("base_url") or settings.DEEPSEEK_BASE_URL).strip().rstrip("/")
    if not base_url:
        raise RuntimeError("未配置 llm base_url")
    if base_url.endswith("/chat/completions"):
        endpoint = base_url
    elif base_url.endswith("/v1"):
        endpoint = f"{base_url}/chat/completions"
    else:
        endpoint = f"{base_url}/chat/completions"

    payload = {
        "model": llm_cfg.get("model") or settings.DEFAULT_LLM_MODEL,
        "messages": messages,
        "temperature": llm_cfg.get("temperature", 0.2),
        "stream": False,
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    with httpx.Client(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
        response = client.post(endpoint, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()

    content = ""
    choices = data.get("choices") or []
    if choices:
        message = choices[0].get("message") or {}
        raw_content = message.get("content")
        if isinstance(raw_content, str):
            content = raw_content
        elif isinstance(raw_content, list):
            parts = []
            for item in raw_content:
                if isinstance(item, dict) and "text" in item:
                    parts.append(str(item["text"]))
            content = "".join(parts)
    if not content:
        raise RuntimeError("LLM 返回空内容")
    return content.strip()


async def call_openai_compatible_llm_stream(messages: List[Dict[str, str]], llm_cfg: Dict[str, Any]):
    api_key = (llm_cfg.get("api_key") or settings.DEEPSEEK_API_KEY or "").strip()
    if not api_key:
        raise RuntimeError("未配置 DEEPSEEK_API_KEY")

    base_url = (llm_cfg.get("base_url") or settings.DEEPSEEK_BASE_URL).strip().rstrip("/")
    if base_url.endswith("/chat/completions"):
        endpoint = base_url
    elif base_url.endswith("/v1"):
        endpoint = f"{base_url}/chat/completions"
    else:
        endpoint = f"{base_url}/chat/completions"

    payload = {
        "model": llm_cfg.get("model") or settings.DEFAULT_LLM_MODEL,
        "messages": messages,
        "temperature": llm_cfg.get("temperature", 0.2),
        "stream": True,
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
        async with client.stream("POST", endpoint, headers=headers, json=payload) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line.startswith("data: "):
                    continue
                data_str = line[6:].strip()
                if data_str == "[DONE]":
                    break
                if not data_str:
                    continue
                try:
                    chunk_json = json.loads(data_str)
                except json.JSONDecodeError:
                    continue
                choices = chunk_json.get("choices", [])
                if not choices:
                    continue
                delta = choices[0].get("delta", {})
                content = delta.get("content", "")
                if content:
                    yield content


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
) -> str:
    if intent == "smalltalk":
        return build_smalltalk_answer(query)
    if intent == "clarify":
        return build_clarify_answer(query, follow_up_fields=follow_up_fields)

    provider = (llm.get("provider") or settings.LLM_PROVIDER or "mock").strip().lower()
    if provider in {"mock", "simple-local", "local"}:
        return mock_answer(query, citation_like, follow_up_fields=follow_up_fields)

    messages: List[Dict[str, str]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(
        history_for_prompt(
            history_messages,
            summary_text=summary_text,
            case_profile_summary=case_profile_summary,
        )
    )
    messages.append(
        {
            "role": "user",
            "content": build_user_prompt(query, citation_like, follow_up_fields=follow_up_fields),
        }
    )

    try:
        answer = call_openai_compatible_llm(messages, llm)
    except Exception as exc:
        logger.warning("真实 LLM 调用失败，降级为 mock 生成: %s", exc)
        answer = mock_answer(query, citation_like, follow_up_fields=follow_up_fields)

    if response_mode == "legal_without_evidence" and "未引用当前知识库材料" not in answer:
        answer = f"{answer}\n\n补充说明：以下判断未引用当前知识库材料，请结合具体事实再核实。"
    if DISCLAIMER not in answer:
        answer = f"{answer}\n\n> {DISCLAIMER}"
    return answer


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
):
    if intent == "smalltalk":
        yield build_smalltalk_answer(query)
        return
    if intent == "clarify":
        yield build_clarify_answer(query, follow_up_fields=follow_up_fields)
        return

    provider = (llm.get("provider") or settings.LLM_PROVIDER or "mock").strip().lower()
    if provider in {"mock", "simple-local", "local"}:
        yield mock_answer(query, citation_like, follow_up_fields=follow_up_fields)
        return

    messages: List[Dict[str, str]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(
        history_for_prompt(
            history_messages,
            summary_text=summary_text,
            case_profile_summary=case_profile_summary,
        )
    )
    messages.append(
        {
            "role": "user",
            "content": build_user_prompt(query, citation_like, follow_up_fields=follow_up_fields),
        }
    )

    try:
        answer_parts = []
        async for chunk in call_openai_compatible_llm_stream(messages, llm):
            answer_parts.append(chunk)
            yield chunk

        full_answer = "".join(answer_parts)
        if response_mode == "legal_without_evidence" and "未引用当前知识库材料" not in full_answer:
            yield "\n\n补充说明：以下判断未引用当前知识库材料，请结合具体事实再核实。"
        if DISCLAIMER not in full_answer:
            yield f"\n\n> {DISCLAIMER}"
    except Exception as exc:
        logger.warning("真实 LLM 流式调用失败，降级为 mock 生成: %s", exc)
        yield mock_answer(query, citation_like, follow_up_fields=follow_up_fields)

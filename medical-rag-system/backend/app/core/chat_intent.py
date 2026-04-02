import re
from typing import Literal


ChatIntent = Literal["smalltalk", "legal_query", "clarify"]
ChatResponseMode = Literal["smalltalk", "legal_with_evidence", "legal_without_evidence", "clarify"]


_SMALLTALK_EXACT = {
    "你好",
    "您好",
    "嗨",
    "哈喽",
    "hello",
    "hi",
    "谢谢",
    "谢谢你",
    "多谢",
    "感谢",
    "拜拜",
    "再见",
    "在吗",
    "在不在",
    "你是谁",
    "你是干嘛的",
    "你能做什么",
    "你可以做什么",
    "你会什么",
}
_SMALLTALK_PREFIXES = ("你好", "您好", "嗨", "哈喽", "hello", "hi")
_SMALLTALK_KEYWORDS = ("你是谁", "你能做什么", "你可以做什么", "你会什么")
_THANKS_KEYWORDS = ("谢谢", "多谢", "感谢")
_CLARIFY_EXACT = {
    "怎么办",
    "该怎么办",
    "咋办",
    "怎么处理",
    "怎么弄",
    "这个呢",
    "这个怎么算",
    "然后呢",
    "下一步呢",
    "接下来呢",
}
_CLARIFY_HINT_PATTERN = re.compile(r"(这个|那个|这种|这种情况|那这种|然后|接下来|上面|前面|咋办|怎么办)$")
_LEGAL_KEYWORDS = (
    "劳动",
    "工资",
    "欠薪",
    "社保",
    "工伤",
    "合同",
    "离职",
    "辞退",
    "赔偿",
    "仲裁",
    "诉讼",
    "用人单位",
    "加班",
    "经济补偿",
    "违约",
    "侵权",
    "起诉",
    "报警",
)


def normalize_query(query: str) -> str:
    text = re.sub(r"\s+", "", (query or "").strip()).lower()
    return re.sub(r"[，。！？、,.!?~～:：;；\"'“”‘’（）()【】\[\]<>《》]", "", text)


def classify_query_intent(query: str) -> ChatIntent:
    normalized = normalize_query(query)
    if not normalized:
        return "clarify"

    if normalized in _SMALLTALK_EXACT:
        return "smalltalk"
    if normalized.startswith(_SMALLTALK_PREFIXES):
        return "smalltalk"
    if any(keyword in normalized for keyword in _SMALLTALK_KEYWORDS):
        return "smalltalk"
    if any(keyword in normalized for keyword in _THANKS_KEYWORDS) and len(normalized) <= 8:
        return "smalltalk"

    if normalized in _CLARIFY_EXACT:
        return "clarify"
    if len(normalized) <= 8 and _CLARIFY_HINT_PATTERN.search(normalized):
        if not any(keyword in normalized for keyword in _LEGAL_KEYWORDS):
            return "clarify"

    return "legal_query"


def should_title_from_query(intent: ChatIntent) -> bool:
    return intent == "legal_query"


def resolve_response_mode(intent: ChatIntent, evidence_count: int) -> ChatResponseMode:
    if intent == "smalltalk":
        return "smalltalk"
    if intent == "clarify":
        return "clarify"
    return "legal_with_evidence" if evidence_count > 0 else "legal_without_evidence"

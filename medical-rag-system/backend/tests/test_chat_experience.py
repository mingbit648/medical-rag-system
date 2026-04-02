import asyncio
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.chat_intent import classify_query_intent
from app.core.generator import generate_answer
from app.core.rag_engine import LegalRagService
from app.services.session_service import TurnStartContext


class FakeSessionService:
    def __init__(self):
        self.completed = []

    def start_turn(self, **kwargs):
        return TurnStartContext(
            session={"session_id": "s_1", "kb_id": "kb_1", "title": "新对话"},
            request_id=kwargs.get("request_id") or "req_1",
            user_message={"msg_id": "msg_user_1"},
            assistant_message={"msg_id": "msg_assistant_1"},
            prompt_context={"recent_messages": [], "summary_text": ""},
            retrieval_query=kwargs["query"],
        )

    def complete_turn(self, **kwargs):
        self.completed.append(kwargs)
        return {"session": {"session_id": kwargs["session_id"], "title": "新对话"}}

    def fail_turn(self, **kwargs):
        raise AssertionError(f"unexpected fail_turn call: {kwargs}")


class ChatExperienceTests(unittest.TestCase):
    def test_classify_query_intent_distinguishes_smalltalk_and_clarify(self):
        self.assertEqual(classify_query_intent("你好"), "smalltalk")
        self.assertEqual(classify_query_intent("你能做什么"), "smalltalk")
        self.assertEqual(classify_query_intent("怎么办"), "clarify")
        self.assertEqual(classify_query_intent("被公司辞退但没签合同怎么办"), "legal_query")

    def test_generate_answer_without_evidence_uses_product_copy(self):
        answer = generate_answer(
            query="公司拖欠工资怎么办？",
            citation_like=[],
            llm={"provider": "mock"},
            history_messages=[],
            summary_text="",
            intent="legal_query",
            response_mode="legal_without_evidence",
        )

        self.assertIn("未引用当前知识库材料", answer)
        self.assertNotIn("未检索到", answer)

    @patch("app.core.rag_engine.rank_bm25", side_effect=AssertionError("smalltalk should skip retrieval"))
    @patch("app.core.rag_engine.rank_dense", side_effect=AssertionError("smalltalk should skip retrieval"))
    def test_chat_smalltalk_skips_retrieval_and_returns_mode_metadata(self, *_):
        service = object.__new__(LegalRagService)
        service.session_service = FakeSessionService()

        result = service.chat(
            user_id="user_1",
            session_id=None,
            kb_id="kb_1",
            query="你好",
            topn={"bm25": 50, "vector": 50},
            fusion={"k": 60},
            rerank={"topk": 30, "topm": 8},
            llm={"provider": "mock"},
            request_id="req_smalltalk",
        )

        self.assertEqual(result["intent"], "smalltalk")
        self.assertEqual(result["response_mode"], "smalltalk")
        self.assertEqual(result["evidence_count"], 0)
        self.assertEqual(result["citations"], [])
        self.assertIn("你好，我在", result["answer_md"])

    def test_chat_stream_clarify_exposes_metadata_and_completion_modes(self):
        service = object.__new__(LegalRagService)
        service.session_service = FakeSessionService()

        async def collect_items():
            items = []
            async for item in service.chat_stream(
                user_id="user_1",
                session_id=None,
                kb_id="kb_1",
                query="怎么办",
                topn={"bm25": 50, "vector": 50},
                fusion={"k": 60},
                rerank={"topk": 30, "topm": 8},
                llm={"provider": "mock"},
                request_id="req_clarify",
            ):
                items.append(item)
            return items

        items = asyncio.run(collect_items())
        metadata = next(item for item in items if item["type"] == "metadata")
        completed = next(item for item in items if item["type"] == "completed")

        self.assertEqual(metadata["intent"], "clarify")
        self.assertEqual(metadata["response_mode"], "clarify")
        self.assertEqual(metadata["evidence_count"], 0)
        self.assertEqual(completed["response_mode"], "clarify")


if __name__ == "__main__":
    unittest.main()

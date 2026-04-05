import asyncio
import sys
import unittest
from contextlib import ExitStack, contextmanager
from pathlib import Path
from unittest.mock import Mock, patch

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.dependencies import require_current_user
from app.main import app
from app.services import SessionBusyError


class FakeChatEngine:
    def __init__(
        self,
        *,
        chat_result=None,
        chat_error=None,
        stream_items=None,
        case_workbench_result=None,
        artifact_result=None,
    ):
        self.chat_result = chat_result or {}
        self.chat_error = chat_error
        self.stream_items = stream_items or []
        self.case_workbench_result = case_workbench_result or {}
        self.artifact_result = artifact_result or {}
        self.chat_calls = []
        self.chat_stream_calls = []
        self.case_workbench_calls = []
        self.evidence_matrix_calls = []
        self.generate_artifact_calls = []
        self.session_service = Mock()

    def chat(self, **kwargs):
        self.chat_calls.append(kwargs)
        if self.chat_error is not None:
            raise self.chat_error
        return self.chat_result

    async def chat_stream(self, **kwargs):
        self.chat_stream_calls.append(kwargs)
        for item in self.stream_items:
            if isinstance(item, Exception):
                raise item
            yield item

    def get_case_workbench(self, **kwargs):
        self.case_workbench_calls.append(kwargs)
        return self.case_workbench_result

    def update_case_workbench(self, **kwargs):
        self.case_workbench_calls.append(kwargs)
        return self.case_workbench_result

    def update_evidence_matrix(self, **kwargs):
        self.evidence_matrix_calls.append(kwargs)
        return self.case_workbench_result

    def generate_case_artifact(self, **kwargs):
        self.generate_artifact_calls.append(kwargs)
        return self.artifact_result


@contextmanager
def patched_chat_environment(engine: FakeChatEngine):
    with ExitStack() as stack:
        app.dependency_overrides[require_current_user] = lambda: {"user_id": "user_test", "role": "admin"}
        stack.callback(app.dependency_overrides.clear)
        stack.enter_context(patch("app.main.get_engine", return_value=engine))
        stack.enter_context(patch("app.routers.chat.get_engine", return_value=engine))
        stack.enter_context(patch("app.routers.chat.require_kb_read_access", side_effect=lambda user, kb_id: {"kb_id": kb_id}))
        yield


class ChatRouterTests(unittest.TestCase):
    def test_chat_completion_route_returns_answer_citations_and_workflow_metadata(self):
        engine = FakeChatEngine(
            chat_result={
                "session_id": "s_123",
                "user_message_id": "msg_user_1",
                "assistant_message_id": "msg_assistant_1",
                "answer_md": "## 结论\n建议先仲裁。[1]",
                "citations": [
                    {
                        "citation_id": "c_1",
                        "chunk_id": "chk_1",
                        "doc_id": "doc_1",
                        "source": {"title": "劳动合同法", "url_or_file": "law.md"},
                        "location": {"page": 1, "section": "第一章", "article_no": "第一条"},
                        "snippet": "劳动者依法享有获得劳动报酬的权利。",
                        "scores": {"bm25": 1.0, "vector": 0.8, "rrf": 0.2, "rerank": 0.9},
                    }
                ],
                "intent": "legal_query",
                "response_mode": "legal_with_evidence",
                "evidence_count": 1,
                "follow_up_fields": ["incident_time"],
                "workflow_stage": "action_plan",
                "identified_issues": ["拖欠工资"],
                "can_estimate_compensation": False,
                "compensation_summary": None,
                "evidence_checklist": [],
                "action_plan": [{"title": "仲裁", "detail": "先固定证据后申请仲裁。"}],
                "consultation_summary": None,
                "debug": {"citation_coverage": {"valid_reference_count": 1}},
                "session": {
                    "session_id": "s_123",
                    "title": "拖欠工资",
                    "case_profile_completeness": "partial",
                    "case_profile": {"missing_fields": ["incident_time"], "completeness": "partial"},
                },
            }
        )

        async def run_request():
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                    return await client.post(
                        "/api/v1/chat/completions",
                        json={"kb_id": "kb_1", "query": "公司拖欠工资怎么办？"},
                    )

        with patched_chat_environment(engine):
            response = asyncio.run(run_request())

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["code"], 0)
        self.assertTrue(payload["trace_id"])
        data = payload["data"]
        self.assertEqual(data["session_id"], "s_123")
        self.assertEqual(data["workflow_stage"], "action_plan")
        self.assertEqual(data["citations"][0]["citation_id"], "c_1")
        self.assertEqual(data["session"]["case_profile_completeness"], "partial")
        self.assertEqual(engine.chat_calls[0]["kb_id"], "kb_1")
        self.assertEqual(engine.chat_calls[0]["topn"]["bm25"], 50)

    def test_chat_completion_route_maps_session_busy_to_conflict(self):
        engine = FakeChatEngine(chat_error=SessionBusyError("当前会话仍有未完成回复，请稍后再试"))

        async def run_request():
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                    return await client.post(
                        "/api/v1/chat/completions",
                        json={"kb_id": "kb_1", "query": "公司拖欠工资怎么办？"},
                    )

        with patched_chat_environment(engine):
            response = asyncio.run(run_request())

        self.assertEqual(response.status_code, 409)
        self.assertIn("未完成回复", response.json()["detail"])

    def test_chat_stream_route_emits_error_event_and_calls_fail_turn(self):
        engine = FakeChatEngine(
            stream_items=[
                {
                    "type": "metadata",
                    "session_id": "s_123",
                    "user_message_id": "msg_user_1",
                    "assistant_message_id": "msg_assistant_1",
                    "citations": [],
                    "intent": "legal_query",
                    "response_mode": "legal_without_evidence",
                    "evidence_count": 0,
                    "case_profile": {"missing_fields": ["incident_time"]},
                    "case_profile_completeness": "partial",
                    "missing_case_fields": ["incident_time"],
                    "follow_up_fields": ["incident_time"],
                    "workflow_stage": "clarify",
                    "identified_issues": [],
                    "can_estimate_compensation": False,
                    "compensation_summary": None,
                    "evidence_checklist": [],
                    "action_plan": [],
                    "consultation_summary": None,
                    "debug": {},
                    "session": {"session_id": "s_123", "title": "拖欠工资"},
                },
                {"type": "chunk", "content": "## 结论\n先补充时间信息。"},
                RuntimeError("stream exploded"),
            ]
        )

        async def run_request():
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                    response = await client.post(
                        "/api/v1/chat/completions:stream",
                        json={"kb_id": "kb_1", "query": "怎么办？"},
                    )
                    return response

        with patched_chat_environment(engine):
            response = asyncio.run(run_request())
        body = response.text

        self.assertEqual(response.status_code, 200)
        self.assertIn("event: metadata", body)
        self.assertIn("event: token", body)
        self.assertIn("event: error", body)
        engine.session_service.fail_turn.assert_called_once()

    def test_case_workbench_route_returns_persisted_workbench_payload(self):
        engine = FakeChatEngine(
            case_workbench_result={
                "case_record": {"case_id": "case_1", "session_id": "s_123", "summary": {"case_title": "拖欠工资案"}},
                "claim_items": [{"claim_type": "wage_arrears", "title": "主张补发拖欠工资"}],
                "evidence_items": [{"evidence_item_id": "cei_1", "title": "工资欠付证明", "status": "missing"}],
                "artifacts": [],
            }
        )

        async def run_request():
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                    return await client.get("/api/v1/chat/sessions/s_123/case-workbench")

        with patched_chat_environment(engine):
            response = asyncio.run(run_request())

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["case_record"]["case_id"], "case_1")
        self.assertEqual(data["claim_items"][0]["claim_type"], "wage_arrears")
        self.assertEqual(engine.case_workbench_calls[0]["session_id"], "s_123")

    def test_generate_artifact_route_returns_new_version(self):
        engine = FakeChatEngine(
            artifact_result={
                "artifact": {
                    "artifact_id": "art_1",
                    "artifact_type": "consultation_memo",
                    "title": "咨询纪要 v1",
                    "version": 1,
                    "status": "generated",
                    "content": {"sections": []},
                },
                "workbench": {"case_record": {"case_id": "case_1"}, "claim_items": [], "evidence_items": [], "artifacts": []},
            }
        )

        async def run_request():
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                    return await client.post(
                        "/api/v1/chat/sessions/s_123/artifacts:generate",
                        json={"artifact_type": "consultation_memo"},
                    )

        with patched_chat_environment(engine):
            response = asyncio.run(run_request())

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["artifact"]["artifact_id"], "art_1")
        self.assertEqual(engine.generate_artifact_calls[0]["artifact_type"], "consultation_memo")


if __name__ == "__main__":
    unittest.main()

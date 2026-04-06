import asyncio
import sys
import unittest
from contextlib import ExitStack, contextmanager
from pathlib import Path
from unittest.mock import patch

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.dependencies import require_current_user
from app.main import app


class FakeE2ERepo:
    def __init__(self):
        self.docs = {
            "doc_1": {
                "doc_id": "doc_1",
                "kb_id": "kb_private_1",
                "title": "劳动法摘要",
                "doc_type": "text",
            }
        }

    def get_document(self, doc_id, *, include_text=False):
        return self.docs.get(doc_id)


class FakeE2EEngine:
    def __init__(self):
        self.repo = FakeE2ERepo()
        self.import_calls = []
        self.index_calls = []
        self.session_calls = []
        self.chat_calls = []
        self.retrieve_calls = []
        self.experiment_calls = []

    def import_document(self, **kwargs):
        self.import_calls.append(kwargs)
        return {"doc_id": "doc_1", "title": "劳动法摘要", "doc_type": "text", "status": "imported"}

    def enqueue_index_job(self, **kwargs):
        self.index_calls.append(kwargs)
        return {
            "job_id": "idxjob_1",
            "doc_id": kwargs["doc_id"],
            "kb_id": "kb_private_1",
            "status": "indexing",
            "parse_status": "indexing",
        }

    def get_doc_status(self, doc_id):
        return {
            "doc_id": doc_id,
            "kb_id": "kb_private_1",
            "title": "劳动法摘要",
            "doc_type": "text",
            "parse_status": "indexing",
            "chunks": 0,
            "created_at": "2026-04-03T00:00:00+00:00",
            "latest_job": {"job_id": "idxjob_1", "status": "indexing", "attempts": 0},
        }

    def create_session(self, **kwargs):
        self.session_calls.append(kwargs)
        return {
            "session_id": "s_e2e_1",
            "kb_id": kwargs["kb_id"],
            "title": kwargs.get("title") or "新对话",
            "status": "active",
            "preview": "",
            "message_count": 0,
            "created_at": "2026-04-03T00:00:00+00:00",
            "updated_at": "2026-04-03T00:00:00+00:00",
            "last_active_at": "2026-04-03T00:00:00+00:00",
            "active_summary_id": None,
            "case_profile_completeness": "empty",
        }

    def chat(self, **kwargs):
        self.chat_calls.append(kwargs)
        return {
            "session_id": kwargs["session_id"],
            "user_message_id": "msg_user_1",
            "assistant_message_id": "msg_assistant_1",
            "answer_md": "## 结论\n建议先固定证据。",
            "citations": [],
            "intent": "legal_query",
            "response_mode": "legal_without_evidence",
            "evidence_count": 0,
            "follow_up_fields": ["incident_time"],
            "workflow_stage": "action_plan",
            "identified_issues": ["解除/辞退补偿"],
            "can_estimate_compensation": False,
            "compensation_summary": None,
            "evidence_checklist": [],
            "action_plan": [{"title": "申请仲裁", "detail": "先准备证据。"}],
            "consultation_summary": None,
            "debug": {
                "runtime": {
                    "timings_ms": {"retrieval_total": 12.0, "generation": 34.0, "total": 46.0},
                    "empty_recall": False,
                    "empty_evidence": True,
                }
            },
            "session": {
                "session_id": kwargs["session_id"],
                "kb_id": "kb_private_1",
                "title": "最小 E2E",
                "status": "active",
                "preview": "建议先固定证据。",
                "message_count": 2,
                "created_at": "2026-04-03T00:00:00+00:00",
                "updated_at": "2026-04-03T00:00:00+00:00",
                "last_active_at": "2026-04-03T00:00:00+00:00",
                "active_summary_id": None,
                "case_profile_completeness": "partial",
                "case_profile": {"missing_fields": ["incident_time"], "completeness": "partial"},
            },
            "case_workbench": None,
        }

    def retrieve_debug(self, **kwargs):
        self.retrieve_calls.append(kwargs)
        return {
            "debug": {
                "bm25": [],
                "vector": [],
                "fusion": [],
                "rerank": [{"chunk_id": "chk_1", "doc_id": "doc_1"}],
                "runtime": {"timings_ms": {"retrieval_total": 8.0, "generation": 0.0, "total": 8.0}},
                "citation_coverage": None,
            }
        }

    def run_experiment(self, **kwargs):
        self.experiment_calls.append(kwargs)
        return {
            "run_id": "run_e2e_1",
            "mode": "four_group_retrieval_benchmark",
            "config": {"kb_id": kwargs["kb_id"]},
            "metrics": {
                "groups": {
                    "bm25_only": {"recall@5": 1.0, "hit@5": 1.0, "mrr": 1.0},
                    "vector_only": {"recall@5": 0.5, "hit@5": 1.0, "mrr": 0.5},
                    "hybrid_no_rerank": {"recall@5": 1.0, "hit@5": 1.0, "mrr": 1.0},
                    "hybrid_rerank": {"recall@5": 1.0, "hit@5": 1.0, "mrr": 1.0},
                },
                "baseline": {"recall@5": 0.5, "mrr": 0.5},
                "improved": {"recall@5": 1.0, "mrr": 1.0},
                "total_cases": 1,
                "cases": [],
            },
            "created_at": "2026-04-03T00:00:00+00:00",
        }


@contextmanager
def patched_e2e_environment(engine: FakeE2EEngine):
    with ExitStack() as stack:
        app.dependency_overrides[require_current_user] = lambda: {"user_id": "user_test", "role": "user"}
        stack.callback(app.dependency_overrides.clear)
        stack.enter_context(patch("app.main.get_engine", return_value=engine))
        stack.enter_context(patch("app.routers.docs.get_engine", return_value=engine))
        stack.enter_context(patch("app.routers.chat.get_engine", return_value=engine))
        stack.enter_context(patch("app.routers.retrieve.get_engine", return_value=engine))
        stack.enter_context(patch("app.routers.experiments.get_engine", return_value=engine))
        stack.enter_context(patch("app.routers.docs.require_kb_write_access", side_effect=lambda user, kb_id: {"kb_id": kb_id}))
        stack.enter_context(patch("app.routers.docs.require_kb_read_access", side_effect=lambda user, kb_id: {"kb_id": kb_id}))
        stack.enter_context(patch("app.routers.chat.require_kb_read_access", side_effect=lambda user, kb_id: {"kb_id": kb_id}))
        stack.enter_context(patch("app.routers.retrieve.require_kb_read_access", side_effect=lambda user, kb_id: {"kb_id": kb_id}))
        stack.enter_context(patch("app.routers.experiments.require_kb_read_access", side_effect=lambda user, kb_id: {"kb_id": kb_id}))
        stack.enter_context(patch("app.routers.docs.audit_event"))
        stack.enter_context(patch("app.routers.experiments.audit_event"))
        yield


class MinimalApiE2ESmokeTests(unittest.TestCase):
    def test_private_user_can_complete_minimal_api_closed_loop(self):
        engine = FakeE2EEngine()

        async def run_flow():
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                    import_response = await client.post(
                        "/api/v1/docs/import",
                        files={"file": ("labor.txt", "劳动法条文".encode("utf-8"), "text/plain")},
                        data={"kb_id": "kb_private_1"},
                    )
                    index_response = await client.post(
                        "/api/v1/docs/doc_1/index",
                        json={"chunk": {"size": 800, "overlap": 200}, "bm25": {"enabled": True}, "vector": {"enabled": True}},
                    )
                    status_response = await client.get("/api/v1/docs/doc_1/status")
                    session_response = await client.post(
                        "/api/v1/chat/sessions",
                        json={"kb_id": "kb_private_1", "title": "最小 E2E"},
                    )
                    message_response = await client.post(
                        "/api/v1/chat/sessions/s_e2e_1/messages",
                        json={"query": "我被辞退了，怎么维权？"},
                    )
                    retrieve_response = await client.post(
                        "/api/v1/retrieve/debug",
                        json={"kb_id": "kb_private_1", "query": "违法辞退怎么维权？"},
                    )
                    experiment_response = await client.post(
                        "/api/v1/experiments/run",
                        json={
                            "kb_id": "kb_private_1",
                            "dataset": [{"query": "违法辞退怎么维权？", "relevant_doc_ids": ["doc_1"]}],
                        },
                    )
                    return (
                        import_response,
                        index_response,
                        status_response,
                        session_response,
                        message_response,
                        retrieve_response,
                        experiment_response,
                    )

        with patched_e2e_environment(engine):
            responses = asyncio.run(run_flow())

        for response in responses:
            self.assertEqual(response.status_code, 200, response.text)

        self.assertEqual(responses[0].json()["data"]["doc_id"], "doc_1")
        self.assertEqual(responses[3].json()["data"]["session_id"], "s_e2e_1")
        self.assertEqual(responses[4].json()["data"]["workflow_stage"], "action_plan")
        self.assertEqual(responses[5].json()["data"]["runtime"]["timings_ms"]["retrieval_total"], 8.0)
        self.assertEqual(responses[6].json()["data"]["run_id"], "run_e2e_1")
        self.assertEqual(engine.session_calls[0]["user_id"], "user_test")
        self.assertEqual(engine.chat_calls[0]["session_id"], "s_e2e_1")
        self.assertEqual(engine.experiment_calls[0]["kb_id"], "kb_private_1")


if __name__ == "__main__":
    unittest.main()

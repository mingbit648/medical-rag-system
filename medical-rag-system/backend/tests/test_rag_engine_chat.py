import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.rag_engine_chat import LegalRagChatMixin


class StubChatEngine(LegalRagChatMixin):
    def __init__(self):
        self.session_service = Mock()
        self.retrieve_result = {}

    def retrieve(self, **kwargs):
        return self.retrieve_result


class RagEngineChatMixinTests(unittest.TestCase):
    def test_chat_passes_claim_items_and_evidence_requirements_into_complete_turn(self):
        engine = StubChatEngine()
        engine.session_service.start_turn.return_value = SimpleNamespace(
            session={
                "session_id": "s_1",
                "kb_id": "kb_1",
                "case_profile": {"matter_type": "labor", "labor": {}, "missing_fields": []},
                "case_profile_completeness": "partial",
            },
            request_id="req_1",
            user_message={"msg_id": "msg_user_1"},
            assistant_message={"msg_id": "msg_assistant_1"},
            prompt_context={"recent_messages": [], "summary_text": ""},
            retrieval_query="公司拖欠工资怎么办",
        )
        engine.session_service.complete_turn.return_value = {
            "session": {
                "session_id": "s_1",
                "case_profile": {"matter_type": "labor", "labor": {}, "missing_fields": []},
                "case_profile_completeness": "partial",
            },
            "case_workbench": {"case_record": {"case_id": "case_1"}},
        }
        engine.retrieve_result = {
            "answer_md": "建议先固定工资流水。",
            "citations": [],
            "intent": "legal_query",
            "response_mode": "legal_without_evidence",
            "evidence_count": 0,
            "workflow": {
                "workflow_stage": "issue_identification",
                "identified_issues": ["拖欠工资"],
                "can_estimate_compensation": False,
                "claim_items": [{"claim_type": "wage_arrears", "title": "主张补发拖欠工资"}],
                "evidence_requirements": [{"issue_code": "wage_arrears", "title": "工资欠付证明"}],
                "compensation_summary": None,
                "evidence_checklist": [],
                "action_plan": [],
                "consultation_summary": None,
                "missing_case_fields": [],
                "follow_up_fields": [],
            },
            "debug": {},
        }

        engine.chat(
            user_id="user_1",
            session_id=None,
            kb_id="kb_1",
            query="公司拖欠工资怎么办",
            topn={"bm25": 10, "vector": 10},
            fusion={"k": 60},
            rerank={"topk": 8, "topm": 4},
            llm={},
            request_id="req_1",
        )

        kwargs = engine.session_service.complete_turn.call_args.kwargs
        self.assertEqual(kwargs["claim_items"], [{"claim_type": "wage_arrears", "title": "主张补发拖欠工资"}])
        self.assertEqual(kwargs["evidence_requirements"], [{"issue_code": "wage_arrears", "title": "工资欠付证明"}])


if __name__ == "__main__":
    unittest.main()

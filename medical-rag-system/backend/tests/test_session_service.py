import sys
import unittest
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.repositories.pg_repository import PgRepository
from app.services.session_service import SessionService


class RecordingCursor:
    def __init__(self, fetchall_rows=None, fetchone_row=None):
        self.fetchall_rows = fetchall_rows or []
        self.fetchone_row = fetchone_row
        self.executed = []

    def execute(self, sql, params=None):
        self.executed.append((" ".join(sql.split()), params))

    def fetchall(self):
        return self.fetchall_rows

    def fetchone(self):
        return self.fetchone_row


class FakeRepo:
    def __init__(self):
        self.sessions = {}
        self.messages = []
        self.case_records = {}
        self.case_evidence_items = {}
        self.case_artifacts = {}

    @contextmanager
    def transaction(self):
        yield object()

    def _get_session(self, cur, session_id, user_id=None, for_update=False):
        session = self.sessions.get(session_id)
        if not session:
            return None
        if user_id and session.get("user_id") != user_id:
            return None
        return dict(session)

    def _insert_session(
        self,
        cur,
        *,
        session_id,
        user_id,
        kb_id,
        title,
        created_at,
        updated_at,
        last_active_at,
        message_count,
        status,
        meta_json,
    ):
        self.sessions[session_id] = {
            "session_id": session_id,
            "user_id": user_id,
            "kb_id": kb_id,
            "title": title,
            "created_at": created_at,
            "updated_at": updated_at,
            "last_active_at": last_active_at,
            "message_count": message_count,
            "status": status,
            "meta_json": dict(meta_json),
            "preview": meta_json.get("preview", ""),
            "active_summary_id": None,
        }

    def _request_id_exists(self, cur, session_id, request_id):
        return False

    def _find_streaming_message(self, cur, session_id):
        return None

    def _get_next_session_seq(self, cur, session_id):
        return len([item for item in self.messages if item["session_id"] == session_id]) + 1

    def _insert_message(self, cur, **payload):
        self.messages.append(dict(payload))
        return dict(payload)

    def _list_messages(self, cur, *, session_id, limit=50, statuses=None, include_citations=False, before_seq=None):
        del cur, include_citations
        items = [dict(item) for item in self.messages if item["session_id"] == session_id]
        if statuses:
            items = [item for item in items if item.get("status") in statuses]
        if before_seq is not None:
            items = [item for item in items if (item.get("session_seq") or 0) < before_seq]
        return items[-limit:]

    def _update_session(
        self,
        cur,
        session_id,
        *,
        title=None,
        status=None,
        updated_at=None,
        last_active_at=None,
        message_count=None,
        active_summary_id=None,
        meta_json=None,
    ):
        session = dict(self.sessions[session_id])
        if title is not None:
            session["title"] = title
        if status is not None:
            session["status"] = status
        if updated_at is not None:
            session["updated_at"] = updated_at
        if last_active_at is not None:
            session["last_active_at"] = last_active_at
        if message_count is not None:
            session["message_count"] = message_count
        if active_summary_id is not None:
            session["active_summary_id"] = active_summary_id
        if meta_json is not None:
            session["meta_json"] = dict(meta_json)
            session["preview"] = meta_json.get("preview", "")
        self.sessions[session_id] = session
        return dict(session)

    def _get_case_record_by_session(self, cur, *, session_id, user_id=None, for_update=False):
        del cur, for_update
        for record in self.case_records.values():
            if record.get("session_id") != session_id:
                continue
            if user_id and record.get("user_id") != user_id:
                continue
            return dict(record)
        return None

    def _upsert_case_record(
        self,
        cur,
        *,
        case_id,
        session_id,
        user_id,
        kb_id,
        case_profile_json,
        workflow_json,
        claims_json,
        summary_json,
        created_at,
        updated_at,
    ):
        del cur
        record = {
            "case_id": case_id,
            "session_id": session_id,
            "user_id": user_id,
            "kb_id": kb_id,
            "case_profile_json": dict(case_profile_json or {}),
            "workflow_json": dict(workflow_json or {}),
            "claims_json": list(claims_json or []),
            "summary_json": dict(summary_json or {}),
            "created_at": created_at,
            "updated_at": updated_at,
        }
        self.case_records[case_id] = record
        return dict(record)

    def _list_case_evidence_items(self, cur, *, case_id):
        del cur
        return [dict(item) for item in self.case_evidence_items.get(case_id, [])]

    def _replace_case_evidence_items(self, cur, *, case_id, items, now_value):
        del cur
        normalized = []
        for item in items:
            payload = dict(item)
            payload["created_at"] = payload.get("created_at") or now_value
            payload["updated_at"] = now_value
            normalized.append(payload)
        self.case_evidence_items[case_id] = normalized
        return [dict(item) for item in normalized]

    def _list_case_artifacts(self, cur, *, case_id):
        del cur
        return [dict(item) for item in self.case_artifacts.get(case_id, [])]


class TestableSessionService(SessionService):
    def _build_prompt_context(self, cur, session_id):
        return {"summary_text": "", "summary_to_seq": 0, "recent_messages": []}

    def _repair_stale_streams(self, cur, session):
        return None


class SessionServiceTests(unittest.TestCase):
    def test_list_sessions_query_excludes_zero_message_rows(self):
        repo = object.__new__(PgRepository)
        cursor = RecordingCursor(
            [
                {
                    "session_id": "s_keep",
                    "title": "已发送",
                    "status": "active",
                    "created_at": "2026-03-15T00:00:00Z",
                    "updated_at": "2026-03-15T00:00:00Z",
                    "last_active_at": "2026-03-15T00:00:00Z",
                    "message_count": 2,
                    "meta_json": {},
                    "active_summary_id": None,
                }
            ]
        )

        items = repo._list_sessions(cursor, user_id="user_1", kb_id="kb_1", limit=20, status="active")

        self.assertEqual([item["session_id"] for item in items], ["s_keep"])
        self.assertIn("COALESCE(s.message_count, 0) > 0", cursor.executed[0][0])
        self.assertIn("s.kb_id = %s", cursor.executed[0][0])

    def test_mark_empty_sessions_deleted_uses_zero_message_guard(self):
        repo = object.__new__(PgRepository)
        cursor = RecordingCursor()

        repo._mark_empty_sessions_deleted(cursor)

        sql = cursor.executed[0][0]
        self.assertIn("SET status = 'deleted'", sql)
        self.assertIn("COALESCE(s.message_count, 0) = 0", sql)
        self.assertIn("NOT EXISTS", sql)

    def test_start_turn_without_session_id_creates_persisted_session(self):
        repo = FakeRepo()
        service = TestableSessionService(repo)

        result = service.start_turn(
            user_id="user_1",
            kb_id="kb_1",
            session_id=None,
            query="公司拖欠工资怎么办？",
            request_id="req_first_turn",
        )

        self.assertTrue(result.session["session_id"].startswith("s_"))
        self.assertEqual(result.session["user_id"], "user_1")
        self.assertEqual(result.session["kb_id"], "kb_1")
        self.assertEqual(result.session["message_count"], 2)
        self.assertEqual(result.user_message["role"], "user")
        self.assertEqual(result.assistant_message["role"], "assistant")
        self.assertEqual(len(repo.messages), 2)
        self.assertEqual(repo.messages[0]["content"], "公司拖欠工资怎么办？")

    def test_start_turn_smalltalk_keeps_default_title(self):
        repo = FakeRepo()
        service = TestableSessionService(repo)

        result = service.start_turn(
            user_id="user_1",
            kb_id="kb_1",
            session_id=None,
            query="你好",
            request_id="req_smalltalk",
            title_from_query=False,
        )

        self.assertEqual(result.session["title"], "新对话")
        self.assertEqual(repo.sessions[result.session["session_id"]]["title"], "新对话")

    def test_update_case_profile_persists_top_level_summary(self):
        repo = FakeRepo()
        repo.sessions["s_1"] = {
            "session_id": "s_1",
            "user_id": "user_1",
            "kb_id": "kb_1",
            "title": "新对话",
            "created_at": "2026-03-15T00:00:00Z",
            "updated_at": "2026-03-15T00:00:00Z",
            "last_active_at": "2026-03-15T00:00:00Z",
            "message_count": 2,
            "status": "active",
            "meta_json": {"preview": "", "last_message_role": None},
            "preview": "",
            "active_summary_id": None,
        }
        service = TestableSessionService(repo)

        result = service.update_case_profile(
            user_id="user_1",
            session_id="s_1",
            patch={
                "matter_type": "labor",
                "incident_region": "深圳",
                "claim_goal": "申请赔偿/补偿",
                "labor": {"contract_status": "unsigned"},
            },
        )

        self.assertEqual(result["case_profile"]["matter_type"], "labor")
        self.assertEqual(result["case_profile"]["incident_region"], "深圳")
        self.assertEqual(result["session"]["case_profile_completeness"], "partial")
        self.assertIn("incident_time", result["missing_fields"])
        self.assertIn("case_workbench", result)
        self.assertEqual(result["case_workbench"]["case_record"]["session_id"], "s_1")


if __name__ == "__main__":
    unittest.main()

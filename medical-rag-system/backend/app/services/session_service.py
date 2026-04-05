import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from app.core.case_workbench import (
    apply_claim_item_updates,
    apply_evidence_item_updates,
    artifact_file_extension,
    build_artifact_content,
    build_artifact_summary_rows,
    build_docx_bytes,
    merge_claim_items,
    merge_evidence_items,
    normalize_case_summary,
    render_sections_as_html,
    render_sections_as_text,
    sanitize_filename,
)
from app.core.case_profile import (
    get_case_profile_summary,
    merge_case_profile,
    normalize_case_profile,
)
from app.core.config import settings
from app.core.labor_workflow import build_labor_workflow_payload
from app.core.session_context import build_retrieval_query, build_session_summary
from app.core.text_utils import PRONOUN_REF_PATTERN, now_iso
from app.repositories import PgRepository


DEFAULT_SESSION_TITLE = "新对话"
STALE_STREAM_MESSAGE = "上一条回复已中断，请重新提问。"


class SessionNotFoundError(KeyError):
    pass


class SessionBusyError(RuntimeError):
    pass


class SessionStateError(RuntimeError):
    pass


class DuplicateRequestError(RuntimeError):
    pass


@dataclass
class TurnStartContext:
    session: Dict[str, Any]
    request_id: str
    user_message: Dict[str, Any]
    assistant_message: Dict[str, Any]
    prompt_context: Dict[str, Any]
    retrieval_query: str


class SessionService:
    def __init__(self, repo: PgRepository):
        self.repo = repo

    @staticmethod
    def _serialize_session(session: Dict[str, Any], *, include_case_profile: bool = False) -> Dict[str, Any]:
        payload = dict(session)
        case_profile = normalize_case_profile((payload.get("meta_json") or {}).get("case_profile"))
        payload["case_profile_completeness"] = case_profile["completeness"]
        if include_case_profile:
            payload["case_profile"] = case_profile
        return payload

    @staticmethod
    def _format_case_record_payload(case_record: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "case_id": case_record.get("case_id"),
            "session_id": case_record.get("session_id"),
            "user_id": case_record.get("user_id"),
            "kb_id": case_record.get("kb_id"),
            "case_profile": case_record.get("case_profile_json") or {},
            "workflow": case_record.get("workflow_json") or {},
            "summary": case_record.get("summary_json") or {},
            "created_at": case_record.get("created_at"),
            "updated_at": case_record.get("updated_at"),
        }

    def _build_case_workbench_response(
        self,
        cur,
        case_record: Dict[str, Any],
        *,
        evidence_items: Optional[List[Dict[str, Any]]] = None,
        artifacts: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        resolved_evidence = evidence_items if evidence_items is not None else self.repo._list_case_evidence_items(cur, case_id=case_record["case_id"])
        resolved_artifacts = artifacts if artifacts is not None else self.repo._list_case_artifacts(cur, case_id=case_record["case_id"])
        return {
            "case_record": self._format_case_record_payload(case_record),
            "claim_items": list(case_record.get("claims_json") or []),
            "evidence_items": resolved_evidence,
            "artifacts": build_artifact_summary_rows(resolved_artifacts),
        }

    def _resolve_case_workflow_payload(
        self,
        cur,
        session: Dict[str, Any],
        workflow_payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if workflow_payload:
            return dict(workflow_payload)

        latest_messages = self.repo._list_messages(
            cur,
            session_id=session["session_id"],
            limit=12,
            statuses=["completed"],
            include_citations=False,
        )
        latest_assistant = next(
            (
                message
                for message in reversed(latest_messages)
                if message.get("role") == "assistant"
            ),
            None,
        )
        assistant_meta = (latest_assistant or {}).get("meta_json") or {}
        if assistant_meta.get("claim_items") and assistant_meta.get("evidence_requirements"):
            return {
                "workflow_stage": assistant_meta.get("workflow_stage"),
                "identified_issue_codes": assistant_meta.get("identified_issue_codes") or [],
                "identified_issues": assistant_meta.get("identified_issues") or [],
                "can_estimate_compensation": assistant_meta.get("can_estimate_compensation"),
                "claim_items": assistant_meta.get("claim_items") or [],
                "evidence_requirements": assistant_meta.get("evidence_requirements") or [],
                "compensation_summary": assistant_meta.get("compensation_summary"),
                "evidence_checklist": assistant_meta.get("evidence_checklist") or [],
                "action_plan": assistant_meta.get("action_plan") or [],
                "consultation_summary": assistant_meta.get("consultation_summary"),
                "missing_case_fields": assistant_meta.get("missing_case_fields") or [],
                "follow_up_fields": assistant_meta.get("follow_up_fields") or [],
                "blocking_missing_fields": assistant_meta.get("blocking_missing_fields") or [],
            }

        session_meta = session.get("meta_json") or {}
        case_profile = normalize_case_profile(session_meta.get("case_profile"))
        return build_labor_workflow_payload(
            query=session_meta.get("last_user_query") or "",
            case_profile=case_profile,
            intent=assistant_meta.get("intent") or "legal_query",
            response_mode=assistant_meta.get("response_mode") or "legal_without_evidence",
            evidence_count=int(assistant_meta.get("evidence_count") or 0),
        )

    def _sync_case_workbench(
        self,
        cur,
        session: Dict[str, Any],
        *,
        user_id: str,
        workflow_payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        existing = self.repo._get_case_record_by_session(cur, session_id=session["session_id"], user_id=user_id, for_update=True)
        resolved_workflow = self._resolve_case_workflow_payload(cur, session, workflow_payload=workflow_payload)
        session_meta = session.get("meta_json") or {}
        case_profile = normalize_case_profile(session_meta.get("case_profile"))
        current_time = now_iso()
        summary_json = normalize_case_summary((existing or {}).get("summary_json"))
        if not summary_json.get("case_title"):
            summary_json["case_title"] = session.get("title") or DEFAULT_SESSION_TITLE

        claim_items = merge_claim_items((existing or {}).get("claims_json") or [], resolved_workflow.get("claim_items") or [])
        case_record = self.repo._upsert_case_record(
            cur,
            case_id=(existing or {}).get("case_id") or f"case_{uuid.uuid4().hex[:12]}",
            session_id=session["session_id"],
            user_id=user_id,
            kb_id=session["kb_id"],
            case_profile_json=case_profile,
            workflow_json=resolved_workflow,
            claims_json=claim_items,
            summary_json=summary_json,
            created_at=(existing or {}).get("created_at") or current_time,
            updated_at=current_time,
        )
        existing_evidence = self.repo._list_case_evidence_items(cur, case_id=case_record["case_id"]) if existing else []
        evidence_items = merge_evidence_items(existing_evidence, resolved_workflow.get("evidence_requirements") or [])
        prepared_evidence: List[Dict[str, Any]] = []
        for index, item in enumerate(evidence_items):
            prepared = dict(item)
            prepared["evidence_item_id"] = prepared.get("evidence_item_id") or f"cei_{uuid.uuid4().hex[:12]}"
            prepared["sort_order"] = index
            prepared_evidence.append(prepared)
        evidence_rows = self.repo._replace_case_evidence_items(
            cur,
            case_id=case_record["case_id"],
            items=prepared_evidence,
            now_value=current_time,
        )
        case_record["claims_json"] = claim_items
        case_record["workflow_json"] = resolved_workflow
        case_record["summary_json"] = summary_json
        return self._build_case_workbench_response(cur, case_record, evidence_items=evidence_rows)

    @staticmethod
    def _format_artifact_detail(artifact: Dict[str, Any]) -> Dict[str, Any]:
        content = artifact.get("content_json") or {}
        return {
            "artifact_id": artifact.get("artifact_id"),
            "artifact_type": artifact.get("artifact_type"),
            "title": artifact.get("title"),
            "status": artifact.get("status"),
            "version": artifact.get("version"),
            "source_artifact_id": artifact.get("source_artifact_id"),
            "content": content,
            "created_at": artifact.get("created_at"),
            "updated_at": artifact.get("updated_at"),
        }

    def create_session(self, user_id: str, kb_id: str, title: Optional[str] = None) -> Dict[str, Any]:
        session_id = f"s_{uuid.uuid4().hex[:12]}"
        now = now_iso()
        created = self.repo.create_session(
            session_id=session_id,
            user_id=user_id,
            kb_id=kb_id,
            title=(title or DEFAULT_SESSION_TITLE).strip() or DEFAULT_SESSION_TITLE,
            created_at=now,
            updated_at=now,
            last_active_at=now,
            message_count=0,
            status="active",
            meta_json={"preview": "", "last_message_role": None},
        )
        serialized = self._serialize_session(created, include_case_profile=True)
        with self.repo.transaction() as cur:
            session = self.repo._get_session(cur, session_id, user_id=user_id, for_update=True)
            if session is not None:
                self._sync_case_workbench(cur, session, user_id=user_id)
        return serialized

    def list_sessions(self, user_id: str, kb_id: str, limit: int = 20, status: Optional[str] = "active") -> List[Dict[str, Any]]:
        return [
            self._serialize_session(item, include_case_profile=False)
            for item in self.repo.list_sessions(user_id=user_id, kb_id=kb_id, limit=limit, status=status)
        ]

    def get_session(self, user_id: str, session_id: str) -> Dict[str, Any]:
        session = self.repo.get_session(session_id, user_id=user_id)
        if session is None:
            raise SessionNotFoundError("会话不存在")
        return self._serialize_session(session, include_case_profile=True)

    def get_session_detail(self, user_id: str, session_id: str, message_limit: int = 50) -> Dict[str, Any]:
        with self.repo.transaction() as cur:
            session = self.repo._get_session(cur, session_id, user_id=user_id, for_update=True)
            if session is None:
                raise SessionNotFoundError("会话不存在")
            self._repair_stale_streams(cur, session)
            session = self.repo._get_session(cur, session_id, user_id=user_id, for_update=False)
            messages = self.repo._list_messages(
                cur,
                session_id=session_id,
                limit=message_limit,
                statuses=None,
                include_citations=True,
            )
            snapshot = self.repo._get_active_context_snapshot(cur, session_id)
            serialized = self._serialize_session(session, include_case_profile=True)
            case_workbench = self._sync_case_workbench(cur, session, user_id=user_id)
            return {
                "session": serialized,
                "messages": messages,
                "active_summary": snapshot,
                "case_profile": serialized["case_profile"],
                "case_workbench": case_workbench,
            }

    def list_messages(self, user_id: str, session_id: str, limit: int = 50, before_seq: Optional[int] = None) -> List[Dict[str, Any]]:
        with self.repo.transaction() as cur:
            session = self.repo._get_session(cur, session_id, user_id=user_id, for_update=True)
            if session is None:
                raise SessionNotFoundError("会话不存在")
            self._repair_stale_streams(cur, session)
            return self.repo._list_messages(
                cur,
                session_id=session_id,
                limit=limit,
                before_seq=before_seq,
                statuses=None,
                include_citations=True,
            )

    def update_session(self, user_id: str, session_id: str, *, title: Optional[str] = None, status: Optional[str] = None) -> Dict[str, Any]:
        normalized_status = status.strip().lower() if status else None
        if normalized_status and normalized_status not in {"active", "archived", "deleted"}:
            raise ValueError("status 仅支持 active / archived / deleted")

        session = self.get_session(user_id, session_id)
        next_title = title.strip() if title else None
        if next_title == "":
            raise ValueError("title 不能为空")

        updated = self.repo.update_session(
            session_id=session_id,
            title=next_title if next_title else None,
            status=normalized_status,
            updated_at=now_iso(),
            last_active_at=session.get("last_active_at"),
            meta_json=session.get("meta_json") or {},
        )
        if updated is None:
            raise SessionNotFoundError("会话不存在")
        return self._serialize_session(updated, include_case_profile=True)

    def delete_session(self, user_id: str, session_id: str) -> Dict[str, Any]:
        session = self.get_session(user_id, session_id)
        deleted = self.repo.update_session(
            session_id=session_id,
            status="deleted",
            updated_at=now_iso(),
            last_active_at=session.get("last_active_at"),
            meta_json=session.get("meta_json") or {},
        )
        if deleted is None:
            raise SessionNotFoundError("会话不存在")
        return self._serialize_session(deleted, include_case_profile=True)

    def update_case_profile(self, user_id: str, session_id: str, patch: Dict[str, Any]) -> Dict[str, Any]:
        now = now_iso()
        with self.repo.transaction() as cur:
            session = self.repo._get_session(cur, session_id, user_id=user_id, for_update=True)
            if session is None:
                raise SessionNotFoundError("会话不存在")

            session_meta = session.get("meta_json") or {}
            case_profile = merge_case_profile(
                session_meta.get("case_profile"),
                patch,
                source="user_edit",
                allow_override=True,
            )
            session_meta["case_profile"] = case_profile
            updated_session = self.repo._update_session(
                cur,
                session_id,
                updated_at=now,
                last_active_at=session.get("last_active_at"),
                meta_json=session_meta,
            )
            if updated_session is None:
                raise SessionNotFoundError("会话不存在")

            serialized = self._serialize_session(updated_session, include_case_profile=True)
            case_workbench = self._sync_case_workbench(cur, updated_session, user_id=user_id)
            return {
                "session": serialized,
                "case_profile": serialized["case_profile"],
                "case_profile_completeness": serialized["case_profile"]["completeness"],
                "missing_fields": list(serialized["case_profile"].get("missing_fields") or []),
                "case_workbench": case_workbench,
            }

    def get_case_workbench(self, user_id: str, session_id: str) -> Dict[str, Any]:
        with self.repo.transaction() as cur:
            session = self.repo._get_session(cur, session_id, user_id=user_id, for_update=True)
            if session is None:
                raise SessionNotFoundError("会话不存在")
            self._repair_stale_streams(cur, session)
            session = self.repo._get_session(cur, session_id, user_id=user_id, for_update=True)
            if session is None:
                raise SessionNotFoundError("会话不存在")
            return self._sync_case_workbench(cur, session, user_id=user_id)

    def update_case_workbench(self, user_id: str, session_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        now = now_iso()
        with self.repo.transaction() as cur:
            session = self.repo._get_session(cur, session_id, user_id=user_id, for_update=True)
            if session is None:
                raise SessionNotFoundError("会话不存在")
            self._repair_stale_streams(cur, session)
            session = self.repo._get_session(cur, session_id, user_id=user_id, for_update=True)
            if session is None:
                raise SessionNotFoundError("会话不存在")

            case_profile_patch = payload.get("case_profile") or {}
            if case_profile_patch:
                session_meta = session.get("meta_json") or {}
                case_profile = merge_case_profile(
                    session_meta.get("case_profile"),
                    case_profile_patch,
                    source="user_edit",
                    allow_override=True,
                )
                session_meta["case_profile"] = case_profile
                updated_session = self.repo._update_session(
                    cur,
                    session_id,
                    updated_at=now,
                    last_active_at=session.get("last_active_at"),
                    meta_json=session_meta,
                )
                if updated_session is None:
                    raise SessionNotFoundError("会话不存在")
                session = updated_session

            workbench = self._sync_case_workbench(cur, session, user_id=user_id)
            case_record = self.repo._get_case_record_by_session(cur, session_id=session_id, user_id=user_id, for_update=True)
            if case_record is None:
                raise SessionNotFoundError("案件工作台不存在")

            claim_items = list(case_record.get("claims_json") or [])
            if payload.get("claim_items"):
                claim_items = apply_claim_item_updates(claim_items, payload["claim_items"])

            summary_json = normalize_case_summary(case_record.get("summary_json"))
            summary_patch = payload.get("summary") or {}
            for key, value in normalize_case_summary(summary_patch).items():
                if key not in summary_json:
                    continue
                if value is not None or key in summary_patch:
                    summary_json[key] = value
            if not summary_json.get("case_title"):
                summary_json["case_title"] = session.get("title") or DEFAULT_SESSION_TITLE

            updated_record = self.repo._upsert_case_record(
                cur,
                case_id=case_record["case_id"],
                session_id=case_record["session_id"],
                user_id=case_record["user_id"],
                kb_id=case_record["kb_id"],
                case_profile_json=case_record.get("case_profile_json") or {},
                workflow_json=case_record.get("workflow_json") or {},
                claims_json=claim_items,
                summary_json=summary_json,
                created_at=case_record.get("created_at") or now,
                updated_at=now,
            )
            return self._build_case_workbench_response(cur, updated_record)

    def update_evidence_matrix(self, user_id: str, session_id: str, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        with self.repo.transaction() as cur:
            session = self.repo._get_session(cur, session_id, user_id=user_id, for_update=True)
            if session is None:
                raise SessionNotFoundError("会话不存在")
            self._repair_stale_streams(cur, session)
            session = self.repo._get_session(cur, session_id, user_id=user_id, for_update=True)
            if session is None:
                raise SessionNotFoundError("会话不存在")
            workbench = self._sync_case_workbench(cur, session, user_id=user_id)
            case_record = self.repo._get_case_record_by_session(cur, session_id=session_id, user_id=user_id, for_update=True)
            if case_record is None:
                raise SessionNotFoundError("案件工作台不存在")
            updated_items = apply_evidence_item_updates(workbench["evidence_items"], items)
            stored_items = self.repo._replace_case_evidence_items(
                cur,
                case_id=case_record["case_id"],
                items=updated_items,
                now_value=now_iso(),
            )
            return self._build_case_workbench_response(cur, case_record, evidence_items=stored_items)

    def generate_case_artifact(
        self,
        user_id: str,
        session_id: str,
        *,
        artifact_type: str,
        regenerate_from_version: Optional[int] = None,
    ) -> Dict[str, Any]:
        now = now_iso()
        with self.repo.transaction() as cur:
            session = self.repo._get_session(cur, session_id, user_id=user_id, for_update=True)
            if session is None:
                raise SessionNotFoundError("会话不存在")
            self._repair_stale_streams(cur, session)
            session = self.repo._get_session(cur, session_id, user_id=user_id, for_update=True)
            if session is None:
                raise SessionNotFoundError("会话不存在")

            workbench = self._sync_case_workbench(cur, session, user_id=user_id)
            case_record = self.repo._get_case_record_by_session(cur, session_id=session_id, user_id=user_id, for_update=True)
            if case_record is None:
                raise SessionNotFoundError("案件工作台不存在")
            evidence_items = self.repo._list_case_evidence_items(cur, case_id=case_record["case_id"])

            source_artifact_id = None
            if regenerate_from_version is not None:
                source_artifact = self.repo._get_case_artifact_by_version(
                    cur,
                    case_id=case_record["case_id"],
                    artifact_type=artifact_type,
                    version=regenerate_from_version,
                )
                if source_artifact is None:
                    raise ValueError("指定的历史版本不存在")
                source_artifact_id = source_artifact.get("artifact_id")

            content = build_artifact_content(
                artifact_type,  # type: ignore[arg-type]
                session_title=session.get("title") or DEFAULT_SESSION_TITLE,
                case_profile=case_record.get("case_profile_json") or {},
                workflow=case_record.get("workflow_json") or {},
                claim_items=case_record.get("claims_json") or [],
                evidence_items=evidence_items,
                summary=case_record.get("summary_json") or {},
            )
            artifact = self.repo._insert_case_artifact(
                cur,
                artifact_id=f"art_{uuid.uuid4().hex[:12]}",
                case_id=case_record["case_id"],
                artifact_type=artifact_type,
                title=content["title"],
                status="generated",
                version=self.repo._get_next_case_artifact_version(cur, case_id=case_record["case_id"], artifact_type=artifact_type),
                source_artifact_id=source_artifact_id,
                content_json=content,
                created_by=user_id,
                created_at=now,
                updated_at=now,
            )
            artifacts = self.repo._list_case_artifacts(cur, case_id=case_record["case_id"])
            return {
                "artifact": self._format_artifact_detail(artifact),
                "workbench": self._build_case_workbench_response(cur, case_record, evidence_items=evidence_items, artifacts=artifacts),
            }

    def get_case_artifact(self, user_id: str, session_id: str, artifact_id: str) -> Dict[str, Any]:
        with self.repo.transaction() as cur:
            session = self.repo._get_session(cur, session_id, user_id=user_id, for_update=True)
            if session is None:
                raise SessionNotFoundError("会话不存在")
            case_record = self.repo._get_case_record_by_session(cur, session_id=session_id, user_id=user_id, for_update=True)
            if case_record is None:
                self._sync_case_workbench(cur, session, user_id=user_id)
                case_record = self.repo._get_case_record_by_session(cur, session_id=session_id, user_id=user_id, for_update=True)
            if case_record is None:
                raise SessionNotFoundError("案件工作台不存在")
            artifact = self.repo._get_case_artifact(cur, artifact_id=artifact_id, case_id=case_record["case_id"])
            if artifact is None:
                raise SessionNotFoundError("产物不存在")
            return self._format_artifact_detail(artifact)

    def update_case_artifact(self, user_id: str, session_id: str, artifact_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        now = now_iso()
        with self.repo.transaction() as cur:
            session = self.repo._get_session(cur, session_id, user_id=user_id, for_update=True)
            if session is None:
                raise SessionNotFoundError("会话不存在")
            case_record = self.repo._get_case_record_by_session(cur, session_id=session_id, user_id=user_id, for_update=True)
            if case_record is None:
                self._sync_case_workbench(cur, session, user_id=user_id)
                case_record = self.repo._get_case_record_by_session(cur, session_id=session_id, user_id=user_id, for_update=True)
            if case_record is None:
                raise SessionNotFoundError("案件工作台不存在")

            artifact = self.repo._get_case_artifact(cur, artifact_id=artifact_id, case_id=case_record["case_id"], for_update=True)
            if artifact is None:
                raise SessionNotFoundError("产物不存在")
            content = dict(artifact.get("content_json") or {})
            title = str(payload.get("title") or artifact.get("title") or "").strip() or str(artifact.get("title") or "未命名产物")
            sections = payload.get("sections") if payload.get("sections") is not None else content.get("sections") or []
            content["sections"] = sections
            content["plain_text"] = render_sections_as_text(title, sections)
            content["html"] = render_sections_as_html(title, sections)
            updated = self.repo._update_case_artifact(
                cur,
                artifact_id=artifact_id,
                title=title,
                status="edited",
                content_json=content,
                updated_at=now,
            )
            if updated is None:
                raise SessionNotFoundError("产物不存在")
            return self._format_artifact_detail(updated)

    def export_case_artifact(self, user_id: str, session_id: str, artifact_id: str, export_format: str) -> Dict[str, Any]:
        artifact = self.get_case_artifact(user_id=user_id, session_id=session_id, artifact_id=artifact_id)
        normalized_format = str(export_format or "txt").strip().lower()
        if normalized_format not in {"txt", "html", "docx"}:
            raise ValueError("export format 仅支持 txt / html / docx")

        title = artifact.get("title") or "未命名产物"
        content = artifact.get("content") or {}
        sections = content.get("sections") or []
        if normalized_format == "html":
            body = content.get("html") or render_sections_as_html(title, sections)
            media_type = "text/html; charset=utf-8"
            payload_bytes = str(body).encode("utf-8")
        elif normalized_format == "docx":
            media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            payload_bytes = build_docx_bytes(title, sections)
        else:
            body = content.get("plain_text") or render_sections_as_text(title, sections)
            media_type = "text/plain; charset=utf-8"
            payload_bytes = str(body).encode("utf-8")

        safe_name = sanitize_filename(title)
        return {
            "file_name": f"{safe_name}.{artifact_file_extension(normalized_format)}",
            "media_type": media_type,
            "content_bytes": payload_bytes,
        }

    def start_turn(
        self,
        *,
        user_id: str,
        kb_id: Optional[str],
        session_id: Optional[str],
        query: str,
        request_id: Optional[str] = None,
        title_from_query: bool = True,
        case_profile_patch: Optional[Dict[str, Any]] = None,
    ) -> TurnStartContext:
        now = now_iso()
        normalized_query = query.strip()
        if not normalized_query:
            raise ValueError("query 不能为空")

        effective_request_id = (request_id or f"req_{uuid.uuid4().hex[:16]}").strip()
        if not effective_request_id:
            effective_request_id = f"req_{uuid.uuid4().hex[:16]}"

        with self.repo.transaction() as cur:
            session = self.repo._get_session(cur, session_id, user_id=user_id, for_update=True) if session_id else None
            if session_id and session is None:
                raise SessionNotFoundError("会话不存在")
            if session is None:
                if not kb_id:
                    raise ValueError("新会话必须绑定知识库")
                session_id = f"s_{uuid.uuid4().hex[:12]}"
                self.repo._insert_session(
                    cur,
                    session_id=session_id,
                    user_id=user_id,
                    kb_id=kb_id,
                    title=self._derive_title(normalized_query) if title_from_query else DEFAULT_SESSION_TITLE,
                    created_at=now,
                    updated_at=now,
                    last_active_at=now,
                    message_count=0,
                    status="active",
                    meta_json={"preview": "", "last_message_role": None},
                )
                session = self.repo._get_session(cur, session_id, user_id=user_id, for_update=True)
            elif kb_id and session.get("kb_id") != kb_id:
                raise SessionStateError("当前会话已绑定其他知识库，请新建会话后再提问")

            if session is None:
                raise SessionNotFoundError("会话不存在")
            if session.get("status") != "active":
                raise SessionStateError("当前会话不可写入，请恢复为 active 后再继续")

            self._repair_stale_streams(cur, session)

            session_meta = session.get("meta_json") or {}
            case_profile = merge_case_profile(
                session_meta.get("case_profile"),
                case_profile_patch,
                source="query_extract",
                allow_override=False,
            )
            session_meta["case_profile"] = case_profile

            if self.repo._request_id_exists(cur, session["session_id"], effective_request_id):
                raise DuplicateRequestError("重复请求，请刷新当前会话后重试")

            streaming_message = self.repo._find_streaming_message(cur, session["session_id"])
            if streaming_message is not None:
                raise SessionBusyError("当前会话仍有未完成回复，请稍后再试")

            prompt_context = self._build_prompt_context(cur, session["session_id"])
            retrieval_query = build_retrieval_query(
                normalized_query,
                summary_text=prompt_context["summary_text"],
                recent_messages=prompt_context["recent_messages"],
                short_query_chars=settings.RETRIEVAL_SHORT_QUERY_CHARS,
                max_recent_user_messages=settings.RETRIEVAL_HISTORY_USER_MESSAGES,
                pronoun_pattern=PRONOUN_REF_PATTERN,
                case_profile_summary=get_case_profile_summary(case_profile),
            )

            next_seq = self.repo._get_next_session_seq(cur, session["session_id"])
            user_message_id = f"msg_{uuid.uuid4().hex[:16]}"
            assistant_message_id = f"msg_{uuid.uuid4().hex[:16]}"

            user_message = self.repo._insert_message(
                cur,
                msg_id=user_message_id,
                session_id=session["session_id"],
                session_seq=next_seq,
                role="user",
                content=normalized_query,
                created_at=now,
                updated_at=now,
                completed_at=now,
                status="completed",
                request_id=effective_request_id,
                message_type="question",
                meta_json={},
            )
            assistant_message = self.repo._insert_message(
                cur,
                msg_id=assistant_message_id,
                session_id=session["session_id"],
                session_seq=next_seq + 1,
                role="assistant",
                content="",
                created_at=now,
                updated_at=now,
                completed_at=None,
                status="streaming",
                request_id=effective_request_id,
                message_type="answer",
                meta_json={},
            )

            session_meta.update(
                {
                    "preview": self._preview(normalized_query, 80),
                    "last_message_role": "user",
                    "last_user_query": self._preview(normalized_query, 160),
                    "case_profile": case_profile,
                }
            )
            title = session.get("title") or DEFAULT_SESSION_TITLE
            if title_from_query and (session.get("message_count", 0) == 0 or title == DEFAULT_SESSION_TITLE):
                title = self._derive_title(normalized_query)
            updated_session = self.repo._update_session(
                cur,
                session["session_id"],
                title=title,
                updated_at=now,
                last_active_at=now,
                message_count=(session.get("message_count") or 0) + 2,
                meta_json=session_meta,
            )
            if updated_session is None:
                raise SessionNotFoundError("会话不存在")

            self._sync_case_workbench(cur, updated_session, user_id=user_id)

            return TurnStartContext(
                session=self._serialize_session(updated_session, include_case_profile=True),
                request_id=effective_request_id,
                user_message=user_message,
                assistant_message=assistant_message,
                prompt_context=prompt_context,
                retrieval_query=retrieval_query,
            )

    def complete_turn(
        self,
        *,
        session_id: str,
        assistant_message_id: str,
        answer_md: str,
        citations: List[Dict[str, Any]],
        debug: Optional[Dict[str, Any]] = None,
        intent: Optional[str] = None,
        response_mode: Optional[str] = None,
        evidence_count: Optional[int] = None,
        missing_case_fields: Optional[List[str]] = None,
        follow_up_fields: Optional[List[str]] = None,
        workflow_stage: Optional[str] = None,
        identified_issues: Optional[List[str]] = None,
        can_estimate_compensation: Optional[bool] = None,
        claim_items: Optional[List[Dict[str, Any]]] = None,
        evidence_requirements: Optional[List[Dict[str, Any]]] = None,
        compensation_summary: Optional[Dict[str, Any]] = None,
        evidence_checklist: Optional[List[Dict[str, Any]]] = None,
        action_plan: Optional[List[Dict[str, Any]]] = None,
        consultation_summary: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = now_iso()
        with self.repo.transaction() as cur:
            session = self.repo._get_session(cur, session_id, for_update=True)
            if session is None:
                raise SessionNotFoundError("会话不存在")
            assistant_message = self.repo._get_message(cur, assistant_message_id, for_update=True)
            if assistant_message is None:
                raise SessionNotFoundError("消息不存在")

            message_meta = assistant_message.get("meta_json") or {}
            message_meta["citations_count"] = len(citations)
            if intent:
                message_meta["intent"] = intent
            if response_mode:
                message_meta["response_mode"] = response_mode
            if evidence_count is not None:
                message_meta["evidence_count"] = evidence_count
            if missing_case_fields is not None:
                message_meta["missing_case_fields"] = missing_case_fields
            if follow_up_fields is not None:
                message_meta["follow_up_fields"] = follow_up_fields
            if workflow_stage:
                message_meta["workflow_stage"] = workflow_stage
            if identified_issues is not None:
                message_meta["identified_issues"] = identified_issues
            if can_estimate_compensation is not None:
                message_meta["can_estimate_compensation"] = can_estimate_compensation
            if claim_items is not None:
                message_meta["claim_items"] = claim_items
            if evidence_requirements is not None:
                message_meta["evidence_requirements"] = evidence_requirements
            if compensation_summary is not None:
                message_meta["compensation_summary"] = compensation_summary
            if evidence_checklist is not None:
                message_meta["evidence_checklist"] = evidence_checklist
            if action_plan is not None:
                message_meta["action_plan"] = action_plan
            if consultation_summary is not None:
                message_meta["consultation_summary"] = consultation_summary
            if debug:
                message_meta["debug"] = debug

            updated_message = self.repo._update_message(
                cur,
                assistant_message_id,
                content=answer_md,
                status="completed",
                updated_at=now,
                completed_at=now,
                meta_json=message_meta,
            )
            session_meta = session.get("meta_json") or {}
            session_meta.update({"preview": self._preview(answer_md, 80), "last_message_role": "assistant"})
            updated_session = self.repo._update_session(
                cur,
                session_id,
                updated_at=now,
                last_active_at=now,
                meta_json=session_meta,
            )
            snapshot = self._refresh_summary(cur, session_id)
            updated_session = self.repo._get_session(cur, session_id)
            if updated_session is None or updated_message is None:
                raise SessionNotFoundError("会话不存在")
            if snapshot is not None:
                updated_session["active_summary_id"] = snapshot["snapshot_id"]
            updated_message["citations"] = citations
            workflow_payload = {
                "workflow_stage": workflow_stage,
                "identified_issues": identified_issues or [],
                "can_estimate_compensation": can_estimate_compensation,
                "claim_items": claim_items or [],
                "evidence_requirements": evidence_requirements or [],
                "compensation_summary": compensation_summary,
                "evidence_checklist": evidence_checklist or [],
                "action_plan": action_plan or [],
                "consultation_summary": consultation_summary,
                "missing_case_fields": missing_case_fields or [],
                "follow_up_fields": follow_up_fields or [],
            }
            case_workbench = self._sync_case_workbench(
                cur,
                updated_session,
                user_id=updated_session["user_id"],
                workflow_payload=workflow_payload,
            )
            return {
                "session": self._serialize_session(updated_session, include_case_profile=True),
                "message": updated_message,
                "active_summary": snapshot,
                "case_workbench": case_workbench,
            }

    def fail_turn(
        self,
        *,
        session_id: str,
        assistant_message_id: str,
        error_message: str,
        partial_content: str = "",
    ) -> Dict[str, Any]:
        now = now_iso()
        with self.repo.transaction() as cur:
            session = self.repo._get_session(cur, session_id, for_update=True)
            if session is None:
                raise SessionNotFoundError("会话不存在")
            assistant_message = self.repo._get_message(cur, assistant_message_id, for_update=True)
            if assistant_message is None:
                raise SessionNotFoundError("消息不存在")

            failure_text = partial_content.strip() or f"生成失败：{error_message}"
            message_meta = assistant_message.get("meta_json") or {}
            message_meta["error"] = error_message

            self.repo._delete_citations_for_message(cur, assistant_message_id)
            updated_message = self.repo._update_message(
                cur,
                assistant_message_id,
                content=failure_text,
                status="error",
                updated_at=now,
                completed_at=now,
                meta_json=message_meta,
            )
            session_meta = session.get("meta_json") or {}
            session_meta.update({"preview": self._preview(failure_text, 80), "last_message_role": "assistant"})
            updated_session = self.repo._update_session(
                cur,
                session_id,
                updated_at=now,
                last_active_at=now,
                meta_json=session_meta,
            )
            return {"session": self._serialize_session(updated_session, include_case_profile=True), "message": updated_message}

    def _build_prompt_context(self, cur, session_id: str) -> Dict[str, Any]:
        snapshot = self.repo._get_active_context_snapshot(cur, session_id)
        after_seq = snapshot["to_seq"] if snapshot else None
        recent_messages = self.repo._list_messages(
            cur,
            session_id=session_id,
            limit=settings.SESSION_CONTEXT_KEEP_RECENT_MESSAGES,
            after_seq=after_seq,
            statuses=["completed"],
            include_citations=False,
        )
        return {
            "summary_text": snapshot["summary_text"] if snapshot else "",
            "summary_to_seq": snapshot["to_seq"] if snapshot else 0,
            "recent_messages": recent_messages,
        }

    def _refresh_summary(self, cur, session_id: str) -> Optional[Dict[str, Any]]:
        completed_messages = self.repo._list_messages(
            cur,
            session_id=session_id,
            limit=settings.SESSION_SUMMARY_SOURCE_MESSAGES,
            statuses=["completed"],
            include_citations=False,
        )
        if len(completed_messages) <= settings.SESSION_SUMMARY_TRIGGER_MESSAGES:
            self.repo._clear_active_context_snapshot(cur, session_id)
            return None

        cutoff_messages = completed_messages[:-settings.SESSION_CONTEXT_KEEP_RECENT_MESSAGES]
        if not cutoff_messages:
            self.repo._clear_active_context_snapshot(cur, session_id)
            return None

        summary_text = build_session_summary(
            cutoff_messages,
            max_chars=settings.SESSION_SUMMARY_MAX_CHARS,
            max_user_items=settings.SESSION_SUMMARY_MAX_USER_ITEMS,
            max_assistant_items=settings.SESSION_SUMMARY_MAX_ASSISTANT_ITEMS,
            item_chars=settings.SESSION_SUMMARY_ITEM_MAX_CHARS,
        )
        if not summary_text:
            self.repo._clear_active_context_snapshot(cur, session_id)
            return None

        snapshot = self.repo._insert_context_snapshot(
            cur,
            snapshot_id=f"scs_{uuid.uuid4().hex[:12]}",
            session_id=session_id,
            from_seq=cutoff_messages[0]["session_seq"],
            to_seq=cutoff_messages[-1]["session_seq"],
            summary_text=summary_text,
            created_at=now_iso(),
            meta_json={"source_message_count": len(cutoff_messages)},
        )
        self.repo._set_active_context_snapshot(cur, session_id, snapshot["snapshot_id"])
        return snapshot

    def _repair_stale_streams(self, cur, session: Dict[str, Any]) -> None:
        streaming_message = self.repo._find_streaming_message(cur, session["session_id"])
        if streaming_message is None:
            return
        if not self._is_stale(streaming_message.get("updated_at") or streaming_message.get("created_at")):
            return
        self.repo._delete_citations_for_message(cur, streaming_message["msg_id"])
        meta_json = streaming_message.get("meta_json") or {}
        meta_json["error"] = "stream_interrupted"
        self.repo._update_message(
            cur,
            streaming_message["msg_id"],
            content=STALE_STREAM_MESSAGE,
            status="error",
            updated_at=now_iso(),
            completed_at=now_iso(),
            meta_json=meta_json,
        )
        session_meta = session.get("meta_json") or {}
        session_meta.update({"preview": STALE_STREAM_MESSAGE, "last_message_role": "assistant"})
        self.repo._update_session(
            cur,
            session["session_id"],
            updated_at=now_iso(),
            last_active_at=session.get("last_active_at"),
            meta_json=session_meta,
        )

    def _is_stale(self, value: Any) -> bool:
        if value is None:
            return True
        if isinstance(value, str):
            try:
                value = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return True
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) - value >= timedelta(seconds=settings.SESSION_STREAM_STALE_SECONDS)

    @staticmethod
    def _derive_title(query: str) -> str:
        title = " ".join((query or "").split()).strip()
        if not title:
            return DEFAULT_SESSION_TITLE
        return title[:28]

    @staticmethod
    def _preview(text: str, max_chars: int) -> str:
        normalized = " ".join((text or "").split()).strip()
        if len(normalized) <= max_chars:
            return normalized
        return f"{normalized[: max_chars - 3].rstrip()}..."

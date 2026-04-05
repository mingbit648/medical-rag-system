import asyncio
import json
import logging
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import Response, StreamingResponse

from app.core.rag_engine import get_engine
from app.dependencies import require_current_user, require_kb_read_access
from app.models.schemas import (
    CaseArtifactGenerateRequest,
    CaseArtifactUpdateRequest,
    CaseProfilePatchRequest,
    CaseWorkbenchPatchRequest,
    ChatCompletionRequest,
    ChatSessionCreateRequest,
    ChatSessionMessageRequest,
    ChatSessionUpdateRequest,
    EvidenceMatrixUpdateRequest,
)
from app.services import DuplicateRequestError, SessionBusyError, SessionNotFoundError, SessionStateError
from app.utils.response import make_trace_id, ok


router = APIRouter()
logger = logging.getLogger(__name__)


def _raise_chat_http_error(exc: Exception) -> None:
    if isinstance(exc, ValueError):
        raise HTTPException(status_code=400, detail=str(exc))
    if isinstance(exc, (KeyError, SessionNotFoundError)):
        raise HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, PermissionError):
        raise HTTPException(status_code=403, detail=str(exc))
    if isinstance(exc, (SessionBusyError, SessionStateError, DuplicateRequestError)):
        raise HTTPException(status_code=409, detail=str(exc))
    raise exc


def _normalize_status_filter(status: str | None) -> str | None:
    if status is None:
        return "active"
    lowered = status.strip().lower()
    if lowered == "all":
        return None
    return lowered or "active"


async def _stream_chat_response(
    request_payload: ChatCompletionRequest | ChatSessionMessageRequest,
    *,
    user_id: str,
    session_id: str | None,
    kb_id: str | None,
):
    trace_id = make_trace_id()
    engine = get_engine()
    logger.info(
        "chat stream start trace_id=%s request_id=%s session_id=%s kb_id=%s user_id=%s",
        trace_id,
        request_payload.request_id,
        session_id,
        kb_id,
        user_id,
    )

    async def event_stream():
        current_session_id = session_id
        user_message_id = None
        assistant_message_id = None
        session_payload = None
        case_workbench = None
        intent = None
        response_mode = None
        evidence_count = 0
        case_profile = None
        case_profile_completeness = None
        missing_case_fields = []
        follow_up_fields = []
        workflow_stage = None
        identified_issues = []
        can_estimate_compensation = False
        claim_items = []
        evidence_requirements = []
        compensation_summary = None
        evidence_checklist = []
        action_plan = []
        consultation_summary = None
        answer_chunks: list[str] = []
        turn_completed = False
        try:
            citations = []

            async for item in engine.chat_stream(
                user_id=user_id,
                session_id=session_id,
                kb_id=kb_id,
                query=request_payload.query,
                request_id=request_payload.request_id,
                topn=request_payload.topn.model_dump(),
                fusion=request_payload.fusion.model_dump(),
                rerank=request_payload.rerank.model_dump(),
                llm=request_payload.llm.model_dump(),
            ):
                item_type = item.get("type")
                if item_type == "metadata":
                    citations = item.get("citations", [])
                    current_session_id = item.get("session_id", session_id)
                    user_message_id = item.get("user_message_id")
                    assistant_message_id = item.get("assistant_message_id")
                    session_payload = item.get("session")
                    case_workbench = item.get("case_workbench")
                    intent = item.get("intent")
                    response_mode = item.get("response_mode")
                    evidence_count = item.get("evidence_count", 0)
                    case_profile = item.get("case_profile")
                    case_profile_completeness = item.get("case_profile_completeness")
                    missing_case_fields = item.get("missing_case_fields", [])
                    follow_up_fields = item.get("follow_up_fields", [])
                    workflow_stage = item.get("workflow_stage")
                    identified_issues = item.get("identified_issues", [])
                    can_estimate_compensation = item.get("can_estimate_compensation", False)
                    claim_items = item.get("claim_items", [])
                    evidence_requirements = item.get("evidence_requirements", [])
                    compensation_summary = item.get("compensation_summary")
                    evidence_checklist = item.get("evidence_checklist", [])
                    action_plan = item.get("action_plan", [])
                    consultation_summary = item.get("consultation_summary")
                    yield f"event: metadata\ndata: {json.dumps(jsonable_encoder(item), ensure_ascii=False)}\n\n"
                elif item_type == "chunk":
                    chunk_text = item.get("content", "")
                    if chunk_text:
                        answer_chunks.append(chunk_text)
                        yield f"event: token\ndata: {json.dumps(chunk_text, ensure_ascii=False)}\n\n"
                        await asyncio.sleep(0)
                elif item_type == "completed":
                    turn_completed = True
                    session_payload = item.get("session", session_payload)
                    case_workbench = item.get("case_workbench", case_workbench)
                    assistant_message_id = item.get("assistant_message_id", assistant_message_id)
                    intent = item.get("intent", intent)
                    response_mode = item.get("response_mode", response_mode)
                    evidence_count = item.get("evidence_count", evidence_count)
                    case_profile = item.get("case_profile", case_profile)
                    case_profile_completeness = item.get("case_profile_completeness", case_profile_completeness)
                    missing_case_fields = item.get("missing_case_fields", missing_case_fields)
                    follow_up_fields = item.get("follow_up_fields", follow_up_fields)
                    workflow_stage = item.get("workflow_stage", workflow_stage)
                    identified_issues = item.get("identified_issues", identified_issues)
                    can_estimate_compensation = item.get("can_estimate_compensation", can_estimate_compensation)
                    claim_items = item.get("claim_items", claim_items)
                    evidence_requirements = item.get("evidence_requirements", evidence_requirements)
                    compensation_summary = item.get("compensation_summary", compensation_summary)
                    evidence_checklist = item.get("evidence_checklist", evidence_checklist)
                    action_plan = item.get("action_plan", action_plan)
                    consultation_summary = item.get("consultation_summary", consultation_summary)

            done_payload = {
                "session_id": current_session_id,
                "user_message_id": user_message_id,
                "assistant_message_id": assistant_message_id,
                "citations": citations,
                "intent": intent,
                "response_mode": response_mode,
                "evidence_count": evidence_count,
                "case_profile": case_profile,
                "case_profile_completeness": case_profile_completeness,
                "missing_case_fields": missing_case_fields,
                "follow_up_fields": follow_up_fields,
                "workflow_stage": workflow_stage,
                "identified_issues": identified_issues,
                "can_estimate_compensation": can_estimate_compensation,
                "claim_items": claim_items,
                "evidence_requirements": evidence_requirements,
                "compensation_summary": compensation_summary,
                "evidence_checklist": evidence_checklist,
                "action_plan": action_plan,
                "consultation_summary": consultation_summary,
                "session": session_payload,
                "case_workbench": case_workbench,
                "trace_id": trace_id,
            }
            logger.info(
                "chat stream done trace_id=%s request_id=%s session_id=%s kb_id=%s user_id=%s workflow_stage=%s",
                trace_id,
                request_payload.request_id,
                current_session_id,
                kb_id,
                user_id,
                workflow_stage,
            )
            yield f"event: done\ndata: {json.dumps(jsonable_encoder(done_payload), ensure_ascii=False)}\n\n"
        except Exception as exc:
            if current_session_id and assistant_message_id and not turn_completed:
                try:
                    engine.session_service.fail_turn(
                        session_id=current_session_id,
                        assistant_message_id=assistant_message_id,
                        error_message=str(exc),
                        partial_content="".join(answer_chunks),
                    )
                except Exception:
                    pass
            logger.exception(
                "chat stream error trace_id=%s request_id=%s session_id=%s kb_id=%s user_id=%s",
                trace_id,
                request_payload.request_id,
                current_session_id,
                kb_id,
                user_id,
            )
            err = {"message": str(exc), "trace_id": trace_id}
            yield f"event: error\ndata: {json.dumps(err, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.post("/sessions")
async def create_session(payload: ChatSessionCreateRequest, user=Depends(require_current_user)):
    trace_id = make_trace_id()
    try:
        require_kb_read_access(user, payload.kb_id)
        result = get_engine().create_session(user_id=user["user_id"], kb_id=payload.kb_id, title=payload.title)
        return ok(result, trace_id=trace_id)
    except Exception as exc:
        _raise_chat_http_error(exc)


@router.get("/sessions")
async def list_sessions(kb_id: str, limit: int = 20, status: str | None = "active", user=Depends(require_current_user)):
    trace_id = make_trace_id()
    if limit <= 0 or limit > 200:
        raise HTTPException(status_code=400, detail="limit 必须在 1~200 之间")
    try:
        require_kb_read_access(user, kb_id)
        result = get_engine().list_sessions(
            user_id=user["user_id"],
            kb_id=kb_id,
            limit=limit,
            status=_normalize_status_filter(status),
        )
        return ok(result, trace_id=trace_id)
    except Exception as exc:
        _raise_chat_http_error(exc)


@router.get("/sessions/{session_id}")
async def get_session_detail(session_id: str, message_limit: int = 50, user=Depends(require_current_user)):
    trace_id = make_trace_id()
    if message_limit <= 0 or message_limit > 500:
        raise HTTPException(status_code=400, detail="message_limit 必须在 1~500 之间")
    try:
        result = get_engine().get_session_detail(
            user_id=user["user_id"],
            session_id=session_id,
            message_limit=message_limit,
        )
        return ok(result, trace_id=trace_id)
    except Exception as exc:
        _raise_chat_http_error(exc)


@router.get("/sessions/{session_id}/messages")
async def list_session_messages(
    session_id: str,
    limit: int = 50,
    before_seq: int | None = None,
    user=Depends(require_current_user),
):
    trace_id = make_trace_id()
    if limit <= 0 or limit > 500:
        raise HTTPException(status_code=400, detail="limit 必须在 1~500 之间")
    try:
        messages = (
            get_engine().get_session_history(user_id=user["user_id"], session_id=session_id, limit=limit)["messages"]
            if before_seq is None
            else get_engine().session_service.list_messages(
                user_id=user["user_id"],
                session_id=session_id,
                limit=limit,
                before_seq=before_seq,
            )
        )
        return ok({"session_id": session_id, "messages": messages}, trace_id=trace_id)
    except Exception as exc:
        _raise_chat_http_error(exc)


@router.patch("/sessions/{session_id}")
async def update_session(session_id: str, payload: ChatSessionUpdateRequest, user=Depends(require_current_user)):
    trace_id = make_trace_id()
    try:
        result = get_engine().update_session(
            user_id=user["user_id"],
            session_id=session_id,
            title=payload.title,
            status=payload.status,
        )
        return ok(result, trace_id=trace_id)
    except Exception as exc:
        _raise_chat_http_error(exc)


@router.patch("/sessions/{session_id}/case-profile")
async def update_case_profile(session_id: str, payload: CaseProfilePatchRequest, user=Depends(require_current_user)):
    trace_id = make_trace_id()
    try:
        result = get_engine().update_case_profile(
            user_id=user["user_id"],
            session_id=session_id,
            patch=payload.model_dump(exclude_none=True),
        )
        return ok(result, trace_id=trace_id)
    except Exception as exc:
        _raise_chat_http_error(exc)


@router.get("/sessions/{session_id}/case-workbench")
async def get_case_workbench(session_id: str, user=Depends(require_current_user)):
    trace_id = make_trace_id()
    try:
        result = get_engine().get_case_workbench(user_id=user["user_id"], session_id=session_id)
        return ok(result, trace_id=trace_id)
    except Exception as exc:
        _raise_chat_http_error(exc)


@router.patch("/sessions/{session_id}/case-workbench")
async def update_case_workbench(session_id: str, payload: CaseWorkbenchPatchRequest, user=Depends(require_current_user)):
    trace_id = make_trace_id()
    try:
        result = get_engine().update_case_workbench(
            user_id=user["user_id"],
            session_id=session_id,
            payload=payload.model_dump(exclude_none=True, exclude_unset=True),
        )
        return ok(result, trace_id=trace_id)
    except Exception as exc:
        _raise_chat_http_error(exc)


@router.put("/sessions/{session_id}/evidence-matrix")
async def update_evidence_matrix(session_id: str, payload: EvidenceMatrixUpdateRequest, user=Depends(require_current_user)):
    trace_id = make_trace_id()
    try:
        result = get_engine().update_evidence_matrix(
            user_id=user["user_id"],
            session_id=session_id,
            items=[item.model_dump(exclude_none=True, exclude_unset=True) for item in payload.items],
        )
        return ok(result, trace_id=trace_id)
    except Exception as exc:
        _raise_chat_http_error(exc)


@router.post("/sessions/{session_id}/artifacts:generate")
async def generate_case_artifact(session_id: str, payload: CaseArtifactGenerateRequest, user=Depends(require_current_user)):
    trace_id = make_trace_id()
    try:
        result = get_engine().generate_case_artifact(
            user_id=user["user_id"],
            session_id=session_id,
            artifact_type=payload.artifact_type,
            regenerate_from_version=payload.regenerate_from_version,
        )
        return ok(result, trace_id=trace_id)
    except Exception as exc:
        _raise_chat_http_error(exc)


@router.get("/sessions/{session_id}/artifacts/{artifact_id}")
async def get_case_artifact(session_id: str, artifact_id: str, user=Depends(require_current_user)):
    trace_id = make_trace_id()
    try:
        result = get_engine().get_case_artifact(
            user_id=user["user_id"],
            session_id=session_id,
            artifact_id=artifact_id,
        )
        return ok(result, trace_id=trace_id)
    except Exception as exc:
        _raise_chat_http_error(exc)


@router.patch("/sessions/{session_id}/artifacts/{artifact_id}")
async def update_case_artifact(
    session_id: str,
    artifact_id: str,
    payload: CaseArtifactUpdateRequest,
    user=Depends(require_current_user),
):
    trace_id = make_trace_id()
    try:
        result = get_engine().update_case_artifact(
            user_id=user["user_id"],
            session_id=session_id,
            artifact_id=artifact_id,
            payload=payload.model_dump(exclude_none=True, exclude_unset=True),
        )
        return ok(result, trace_id=trace_id)
    except Exception as exc:
        _raise_chat_http_error(exc)


@router.get("/sessions/{session_id}/artifacts/{artifact_id}/export")
async def export_case_artifact(session_id: str, artifact_id: str, format: str = "txt", user=Depends(require_current_user)):
    try:
        result = get_engine().export_case_artifact(
            user_id=user["user_id"],
            session_id=session_id,
            artifact_id=artifact_id,
            export_format=format,
        )
        file_name = str(result["file_name"])
        quoted_name = quote(file_name)
        headers = {
            "Content-Disposition": f"attachment; filename=\"artifact\"; filename*=UTF-8''{quoted_name}",
        }
        return Response(content=result["content_bytes"], media_type=result["media_type"], headers=headers)
    except Exception as exc:
        _raise_chat_http_error(exc)


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str, user=Depends(require_current_user)):
    trace_id = make_trace_id()
    try:
        get_engine().delete_session(user_id=user["user_id"], session_id=session_id)
        return ok({"session_id": session_id, "deleted": True}, trace_id=trace_id)
    except Exception as exc:
        _raise_chat_http_error(exc)


@router.post("/sessions/{session_id}/messages")
async def create_session_message(session_id: str, payload: ChatSessionMessageRequest, user=Depends(require_current_user)):
    trace_id = make_trace_id()
    try:
        logger.info(
            "chat message start trace_id=%s request_id=%s session_id=%s kb_id=%s user_id=%s",
            trace_id,
            payload.request_id,
            session_id,
            None,
            user["user_id"],
        )
        result = get_engine().chat(
            user_id=user["user_id"],
            session_id=session_id,
            kb_id=None,
            query=payload.query,
            request_id=payload.request_id,
            topn=payload.topn.model_dump(),
            fusion=payload.fusion.model_dump(),
            rerank=payload.rerank.model_dump(),
            llm=payload.llm.model_dump(),
        )
        logger.info(
            "chat message done trace_id=%s request_id=%s session_id=%s user_id=%s workflow_stage=%s",
            trace_id,
            payload.request_id,
            result.get("session_id", session_id),
            user["user_id"],
            result.get("workflow_stage"),
        )
        return ok(result, trace_id=trace_id)
    except Exception as exc:
        _raise_chat_http_error(exc)


@router.post("/sessions/{session_id}/messages:stream")
async def create_session_message_stream(session_id: str, payload: ChatSessionMessageRequest, user=Depends(require_current_user)):
    return await _stream_chat_response(payload, user_id=user["user_id"], session_id=session_id, kb_id=None)


@router.post("/completions")
async def chat_completions(payload: ChatCompletionRequest, user=Depends(require_current_user)):
    trace_id = make_trace_id()
    effective_kb_id = None if payload.session_id else payload.kb_id
    if not payload.session_id and not effective_kb_id:
        raise HTTPException(status_code=400, detail="新建会话时必须提供 kb_id")
    try:
        if effective_kb_id:
            require_kb_read_access(user, effective_kb_id)
        logger.info(
            "chat completion start trace_id=%s request_id=%s session_id=%s kb_id=%s user_id=%s",
            trace_id,
            payload.request_id,
            payload.session_id,
            effective_kb_id,
            user["user_id"],
        )
        result = get_engine().chat(
            user_id=user["user_id"],
            session_id=payload.session_id,
            kb_id=effective_kb_id,
            query=payload.query,
            request_id=payload.request_id,
            topn=payload.topn.model_dump(),
            fusion=payload.fusion.model_dump(),
            rerank=payload.rerank.model_dump(),
            llm=payload.llm.model_dump(),
        )
        logger.info(
            "chat completion done trace_id=%s request_id=%s session_id=%s kb_id=%s user_id=%s workflow_stage=%s",
            trace_id,
            payload.request_id,
            result.get("session_id", payload.session_id),
            effective_kb_id,
            user["user_id"],
            result.get("workflow_stage"),
        )
        return ok(result, trace_id=trace_id)
    except Exception as exc:
        _raise_chat_http_error(exc)


@router.post("/completions:stream")
async def chat_completions_stream(payload: ChatCompletionRequest, user=Depends(require_current_user)):
    effective_kb_id = None if payload.session_id else payload.kb_id
    if not payload.session_id and not effective_kb_id:
        raise HTTPException(status_code=400, detail="新建会话时必须提供 kb_id")
    if effective_kb_id:
        require_kb_read_access(user, effective_kb_id)
    return await _stream_chat_response(
        payload,
        user_id=user["user_id"],
        session_id=payload.session_id,
        kb_id=effective_kb_id,
    )


@router.get("/history/{session_id}")
async def chat_history(session_id: str, limit: int = 50, user=Depends(require_current_user)):
    trace_id = make_trace_id()
    if limit <= 0 or limit > 500:
        raise HTTPException(status_code=400, detail="limit 必须在 1~500 之间")
    try:
        result = get_engine().get_session_history(user_id=user["user_id"], session_id=session_id, limit=limit)
        return ok(result, trace_id=trace_id)
    except Exception as exc:
        _raise_chat_http_error(exc)

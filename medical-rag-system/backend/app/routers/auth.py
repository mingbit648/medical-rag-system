from fastapi import APIRouter, HTTPException, Request, Response

from app.core.config import settings
from app.core.rag_engine import get_engine
from app.core.security import auth_cookie_secure
from app.models.schemas import AuthLoginRequest, AuthRegisterRequest
from app.services import AuthConflictError, AuthForbiddenError, AuthUnauthorizedError
from app.utils.audit import audit_event
from app.utils.response import make_trace_id, ok


router = APIRouter()


def _set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.AUTH_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=auth_cookie_secure(),
        samesite="lax",
        max_age=settings.AUTH_SESSION_DAYS * 24 * 60 * 60,
        path="/",
    )


def _clear_auth_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.AUTH_COOKIE_NAME,
        path="/",
        secure=auth_cookie_secure(),
        samesite="lax",
    )


@router.post("/register")
async def register(payload: AuthRegisterRequest, response: Response):
    trace_id = make_trace_id()
    engine = get_engine()
    try:
        user, token = engine.auth_service.register(
            email=payload.email,
            password=payload.password,
            display_name=payload.display_name,
        )
        _set_auth_cookie(response, token)
        audit_event(
            "auth.register",
            user=user,
            trace_id=trace_id,
            resource_type="user",
            resource_id=user.get("user_id"),
            details={"email": user.get("email")},
        )
        return ok({"user": user, "default_kb_id": user.get("default_kb_id")}, trace_id=trace_id)
    except AuthConflictError as exc:
        audit_event("auth.register", status="conflict", trace_id=trace_id, details={"email": payload.email})
        raise HTTPException(status_code=409, detail=str(exc))
    except ValueError as exc:
        audit_event("auth.register", status="invalid", trace_id=trace_id, details={"email": payload.email})
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/login")
async def login(payload: AuthLoginRequest, response: Response):
    trace_id = make_trace_id()
    engine = get_engine()
    try:
        user, token = engine.auth_service.login(email=payload.email, password=payload.password)
        _set_auth_cookie(response, token)
        audit_event(
            "auth.login",
            user=user,
            trace_id=trace_id,
            resource_type="user",
            resource_id=user.get("user_id"),
            details={"email": user.get("email")},
        )
        return ok({"user": user, "default_kb_id": user.get("default_kb_id")}, trace_id=trace_id)
    except AuthUnauthorizedError as exc:
        audit_event("auth.login", status="unauthorized", trace_id=trace_id, details={"email": payload.email})
        raise HTTPException(status_code=401, detail=str(exc))
    except AuthForbiddenError as exc:
        audit_event("auth.login", status="forbidden", trace_id=trace_id, details={"email": payload.email})
        raise HTTPException(status_code=403, detail=str(exc))


@router.post("/logout")
async def logout(request: Request, response: Response):
    trace_id = make_trace_id()
    token = request.cookies.get(settings.AUTH_COOKIE_NAME)
    user = get_engine().auth_service.get_current_user(token or "") if token else None
    if token:
        get_engine().auth_service.logout(token)
    if user:
        audit_event(
            "auth.logout",
            user=user,
            trace_id=trace_id,
            resource_type="user",
            resource_id=user.get("user_id"),
            details={"email": user.get("email")},
        )
    _clear_auth_cookie(response)
    return ok({"success": True}, trace_id=trace_id)


@router.get("/me")
async def me(request: Request, response: Response):
    trace_id = make_trace_id()
    token = request.cookies.get(settings.AUTH_COOKIE_NAME)
    user = get_engine().auth_service.get_current_user(token or "")
    if not user:
        _clear_auth_cookie(response)
        raise HTTPException(status_code=401, detail="未登录或登录已失效")
    return ok({"user": user, "default_kb_id": user.get("default_kb_id")}, trace_id=trace_id)

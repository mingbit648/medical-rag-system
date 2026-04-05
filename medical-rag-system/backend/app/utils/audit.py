from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from app.core.config import BACKEND_ROOT, settings
from app.core.text_utils import now_iso


_AUDIT_LOGGER_NAME = "legal_rag.audit"


def _resolve_audit_log_path() -> Path:
    configured = Path(settings.AUDIT_LOG_PATH)
    if configured.is_absolute():
        return configured
    return BACKEND_ROOT / configured


def _get_audit_logger() -> logging.Logger:
    logger = logging.getLogger(_AUDIT_LOGGER_NAME)
    log_path = _resolve_audit_log_path()
    for handler in logger.handlers:
        if isinstance(handler, logging.FileHandler) and Path(handler.baseFilename) == log_path:
            logger.setLevel(logging.INFO)
            logger.propagate = False
            return logger

    log_path.parent.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger


def audit_event(
    event_type: str,
    *,
    status: str = "success",
    user: dict[str, Any] | None = None,
    trace_id: str | None = None,
    resource_type: str | None = None,
    resource_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    payload = {
        "timestamp": now_iso(),
        "event_type": event_type,
        "status": status,
        "trace_id": trace_id,
        "user_id": (user or {}).get("user_id"),
        "user_role": (user or {}).get("role"),
        "resource_type": resource_type,
        "resource_id": resource_id,
        "details": details or {},
    }
    _get_audit_logger().info(json.dumps(payload, ensure_ascii=False))

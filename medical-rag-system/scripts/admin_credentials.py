from __future__ import annotations

import os


FORBIDDEN_BOOTSTRAP_PASSWORDS = frozenset({"Admin123456!", "ChangeMe123!"})


def resolve_admin_credentials(email: str | None, password: str | None, *, purpose: str) -> tuple[str, str]:
    resolved_email = (email or os.getenv("BOOTSTRAP_ADMIN_EMAIL") or "admin@example.com").strip() or "admin@example.com"
    raw_password = password if password is not None else os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")
    resolved_password = (raw_password or "").strip()

    if not resolved_password:
        raise RuntimeError(f"{purpose} 需要显式提供 BOOTSTRAP_ADMIN_PASSWORD 或 --admin-password，仓库不再内置默认管理员口令。")
    if resolved_password in FORBIDDEN_BOOTSTRAP_PASSWORDS:
        raise RuntimeError(f"{purpose} 检测到演示默认口令，请显式覆盖 BOOTSTRAP_ADMIN_PASSWORD 后重试。")
    return resolved_email, resolved_password

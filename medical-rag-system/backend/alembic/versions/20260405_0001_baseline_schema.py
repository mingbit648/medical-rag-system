"""baseline schema from scripts/init-db.sql

Revision ID: 20260405_0001
Revises:
Create Date: 2026-04-05 00:01:00
"""
from __future__ import annotations

from pathlib import Path

from alembic import op


revision = "20260405_0001"
down_revision = None
branch_labels = None
depends_on = None

INIT_SQL_PATH = Path(__file__).resolve().parents[3] / "scripts" / "init-db.sql"


def upgrade() -> None:
    sql_text = INIT_SQL_PATH.read_text(encoding="utf-8")
    op.get_bind().exec_driver_sql(sql_text)


def downgrade() -> None:
    statements = [
        "DROP TABLE IF EXISTS citations CASCADE",
        "DROP TABLE IF EXISTS auth_sessions CASCADE",
        "DROP TABLE IF EXISTS session_context_snapshots CASCADE",
        "DROP TABLE IF EXISTS messages CASCADE",
        "DROP TABLE IF EXISTS sessions CASCADE",
        "DROP TABLE IF EXISTS runs CASCADE",
        "DROP TABLE IF EXISTS index_jobs CASCADE",
        "DROP TABLE IF EXISTS indices_state CASCADE",
        "DROP TABLE IF EXISTS chunks CASCADE",
        "DROP TABLE IF EXISTS documents CASCADE",
        "DROP TABLE IF EXISTS knowledge_bases CASCADE",
        "DROP TABLE IF EXISTS users CASCADE",
    ]
    bind = op.get_bind()
    for statement in statements:
        bind.exec_driver_sql(statement)

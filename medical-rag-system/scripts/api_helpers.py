from __future__ import annotations

import os
import re
import time
import asyncio
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import httpx


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_API_BASE = os.getenv("LEGAL_RAG_API_BASE", "http://127.0.0.1:8001")
DEFAULT_ADMIN_EMAIL = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "admin@example.com")
DEFAULT_DEMO_KB_NAMES = ("劳动争议演示库-v2", "劳动争议演示库")
DEMO_DOC_TITLE_HINTS = (
    "劳动合同法-未签合同与解除摘录",
    "劳动争议调解仲裁法-程序摘录",
    "劳动报酬与解除补偿演示要点",
    "未签合同与辞退补偿审查要点",
    "拖欠工资维权提示",
    "劳动仲裁演示流程清单",
    "劳动仲裁申请书示范模板",
    "劳动关系与欠薪证据清单样本",
    "考勤与解除通知样本",
)


CASE_PROFILE_TOP_LEVEL_KEYS = (
    "matter_type",
    "incident_time",
    "incident_region",
    "user_role",
    "claim_goal",
    "facts_summary",
)
CASE_PROFILE_LABOR_KEYS = (
    "employment_status",
    "contract_status",
    "salary_status",
    "dispute_stage",
    "employment_start_date",
    "termination_date",
    "avg_month_salary",
    "termination_reason",
    "social_insurance_status",
    "wage_arrears_status",
    "wage_arrears_amount_or_months",
    "overtime_dispute",
)


def load_health(client: httpx.Client) -> dict[str, Any]:
    response = client.get("/health", timeout=10.0)
    response.raise_for_status()
    return response.json()


class _SyncASGIClient:
    def __init__(self, app, *, base_url: str, timeout: float):
        self._app = app
        self._base_url = base_url
        self._timeout = timeout
        self._loop = asyncio.new_event_loop()
        self._lifespan_cm = None
        self._transport = None
        self._client = None
        self.headers = None
        self.cookies = None

    def __enter__(self):
        asyncio.set_event_loop(self._loop)
        self._lifespan_cm = self._app.router.lifespan_context(self._app)
        self._loop.run_until_complete(self._lifespan_cm.__aenter__())
        self._transport = httpx.ASGITransport(app=self._app)
        self._client = httpx.AsyncClient(
            transport=self._transport,
            base_url=self._base_url,
            follow_redirects=True,
            timeout=self._timeout,
        )
        self.headers = self._client.headers
        self.cookies = self._client.cookies
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            if self._client is not None:
                self._loop.run_until_complete(self._client.aclose())
            if self._lifespan_cm is not None:
                self._loop.run_until_complete(self._lifespan_cm.__aexit__(exc_type, exc, tb))
        finally:
            asyncio.set_event_loop(None)
            self._loop.close()

    def request(self, method: str, url: str, **kwargs):
        return self._loop.run_until_complete(self._client.request(method, url, **kwargs))

    def get(self, url: str, **kwargs):
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs):
        return self.request("POST", url, **kwargs)

    def patch(self, url: str, **kwargs):
        return self.request("PATCH", url, **kwargs)

    def put(self, url: str, **kwargs):
        return self.request("PUT", url, **kwargs)

    def delete(self, url: str, **kwargs):
        return self.request("DELETE", url, **kwargs)


@contextmanager
def open_api_client(api_base: str, *, timeout: float = 60.0):
    normalized = (api_base or "").strip().lower()
    if normalized in {"asgi://local", "inprocess://local", "local://app"}:
        backend_root = REPO_ROOT / "backend"
        import sys

        if str(backend_root) not in sys.path:
            sys.path.insert(0, str(backend_root))
        from app.main import app

        with _SyncASGIClient(app, base_url="http://testserver", timeout=timeout) as client:
            yield client
        return

    with httpx.Client(base_url=api_base, timeout=timeout, follow_redirects=True) as client:
        yield client


def login(client: httpx.Client, *, email: str, password: str) -> dict[str, Any]:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password}, timeout=20.0)
    response.raise_for_status()
    session_cookie = response.cookies.get("legal_rag_session") or client.cookies.get("legal_rag_session")
    if session_cookie:
        client.headers["Cookie"] = f"legal_rag_session={session_cookie}"
    return response.json()["data"]


def normalize_doc_title(value: str) -> str:
    text = (value or "").replace("# ", "").strip()
    if not text:
        return ""
    text = Path(text).stem
    text = re.sub(r"^\d{1,3}[-_ ]+[^\-]+[-_ ]+", "", text)
    text = re.sub(r"^\d{1,3}[-_ ]+", "", text)
    return re.sub(r"\s+", "", text)


def normalize_kb_name(value: str | None, *, fallback: str) -> str:
    text = (value or "").strip()
    if text and "?" not in text and "�" not in text:
        return text
    return fallback


def list_knowledge_bases(client: httpx.Client) -> list[dict[str, Any]]:
    response = client.get("/api/v1/knowledge-bases", timeout=20.0)
    response.raise_for_status()
    return response.json()["data"]["items"]


def list_documents(client: httpx.Client, kb_id: str) -> list[dict[str, Any]]:
    response = client.get("/api/v1/docs", params={"kb_id": kb_id}, timeout=30.0)
    response.raise_for_status()
    return response.json()["data"]["items"]


def choose_knowledge_base(
    client: httpx.Client,
    *,
    preferred_kb_id: str | None = None,
    preferred_names: tuple[str, ...] = DEFAULT_DEMO_KB_NAMES,
    title_hints: tuple[str, ...] = DEMO_DOC_TITLE_HINTS,
) -> dict[str, Any]:
    items = list_knowledge_bases(client)
    if preferred_kb_id:
        for item in items:
            if item["kb_id"] == preferred_kb_id:
                return item
    for preferred_name in preferred_names:
        for item in items:
            if item["name"] == preferred_name:
                return item
    best_item = None
    best_score = -1
    best_doc_count = -1
    richest_item = None
    richest_doc_count = -1
    for item in items:
        docs = list_documents(client, item["kb_id"])
        doc_count = len(docs)
        titles = [normalize_doc_title(doc.get("title", "")) for doc in docs]
        score = sum(
            1
            for hint in title_hints
            if any(hint == title or hint in title or title in hint for title in titles)
        )
        if doc_count > richest_doc_count:
            richest_item = item
            richest_doc_count = doc_count
        if score > best_score or (score == best_score and doc_count > best_doc_count):
            best_item = item
            best_score = score
            best_doc_count = doc_count
    if best_item and (best_score > 0 or best_doc_count > 0):
        return best_item
    if richest_item and richest_doc_count > 0:
        return richest_item
    if not items:
        raise RuntimeError("当前账号下没有可用知识库")
    return items[0]


def create_or_get_knowledge_base(client: httpx.Client, *, name: str, description: str | None = None) -> dict[str, Any]:
    items = list_knowledge_bases(client)
    for item in items:
        if item["name"] == name:
            return item
    response = client.post(
        "/api/v1/knowledge-bases",
        json={"name": name, "description": description},
        timeout=20.0,
    )
    response.raise_for_status()
    return response.json()["data"]


def create_chat_session(client: httpx.Client, *, kb_id: str, title: str) -> str:
    response = client.post("/api/v1/chat/sessions", json={"kb_id": kb_id, "title": title}, timeout=20.0)
    response.raise_for_status()
    return response.json()["data"]["session_id"]


def patch_case_profile(client: httpx.Client, *, session_id: str, patch: dict[str, Any]) -> dict[str, Any]:
    response = client.patch(f"/api/v1/chat/sessions/{session_id}/case-profile", json=patch, timeout=20.0)
    response.raise_for_status()
    return response.json()["data"]


def send_session_message(
    client: httpx.Client,
    *,
    session_id: str,
    query: str,
    topn: dict[str, int] | None = None,
    fusion: dict[str, Any] | None = None,
    rerank: dict[str, Any] | None = None,
    request_timeout: float = 180.0,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"query": query}
    if topn is not None:
        payload["topn"] = topn
    if fusion is not None:
        payload["fusion"] = fusion
    if rerank is not None:
        payload["rerank"] = rerank
    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        json=payload,
        timeout=request_timeout,
    )
    response.raise_for_status()
    return response.json()["data"]


def build_case_profile_patch(profile: dict[str, Any] | None) -> dict[str, Any]:
    if not profile:
        return {}
    patch: dict[str, Any] = {}
    for key in CASE_PROFILE_TOP_LEVEL_KEYS:
        if key in profile and profile[key] is not None:
            patch[key] = profile[key]
    labor_payload = profile.get("labor") or {}
    labor_patch = {key: labor_payload[key] for key in CASE_PROFILE_LABOR_KEYS if key in labor_payload and labor_payload[key] is not None}
    if labor_patch:
        patch["labor"] = labor_patch
    return patch


def import_document_file(
    client: httpx.Client,
    *,
    kb_id: str,
    file_path: Path,
    doc_type: str | None = None,
    overwrite_doc_id: str | None = None,
    source_url: str | None = None,
) -> dict[str, Any]:
    form_data: dict[str, Any] = {"kb_id": kb_id}
    if doc_type:
        form_data["doc_type"] = doc_type
    if overwrite_doc_id:
        form_data["overwrite_doc_id"] = overwrite_doc_id
    if source_url:
        form_data["source_url"] = source_url
    with file_path.open("rb") as handle:
        response = client.post(
            "/api/v1/docs/import",
            data=form_data,
            files={"file": (file_path.name, handle)},
            timeout=120.0,
        )
    response.raise_for_status()
    return response.json()["data"]


def enqueue_index_job(
    client: httpx.Client,
    *,
    doc_id: str,
    chunk_size: int = 800,
    chunk_overlap: int = 200,
) -> dict[str, Any]:
    response = client.post(
        f"/api/v1/docs/{doc_id}/index",
        json={
            "chunk": {"size": chunk_size, "overlap": chunk_overlap},
            "bm25": {"enabled": True},
            "vector": {"enabled": True, "embed_model": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"},
        },
        timeout=30.0,
    )
    response.raise_for_status()
    return response.json()["data"]


def wait_for_document_status(
    client: httpx.Client,
    *,
    doc_id: str,
    timeout_seconds: int = 180,
    poll_seconds: float = 2.0,
) -> dict[str, Any]:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        response = client.get(f"/api/v1/docs/{doc_id}/status", timeout=20.0)
        response.raise_for_status()
        payload = response.json()["data"]
        if payload.get("parse_status") in {"indexed", "failed"}:
            return payload
        time.sleep(poll_seconds)
    raise TimeoutError(f"文档索引超时: {doc_id}")


def update_document_category(client: httpx.Client, *, doc_id: str, category: str | None) -> dict[str, Any]:
    response = client.patch(f"/api/v1/docs/{doc_id}/category", json={"category": category}, timeout=20.0)
    response.raise_for_status()
    return response.json()["data"]

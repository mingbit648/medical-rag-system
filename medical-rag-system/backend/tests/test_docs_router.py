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


class FakeDocsRepo:
    def __init__(self):
        self.docs = {
            "doc_1": {
                "doc_id": "doc_1",
                "kb_id": "kb_1",
                "title": "劳动法摘要",
                "doc_type": "text",
            }
        }

    def get_document(self, doc_id, *, include_text=False):
        return self.docs.get(doc_id)


class FakeDocsEngine:
    def __init__(self):
        self.repo = FakeDocsRepo()
        self.import_calls = []
        self.index_calls = []
        self.status_calls = []

    def import_document(self, **kwargs):
        self.import_calls.append(kwargs)
        return {
            "doc_id": "doc_1",
            "title": "劳动法摘要",
            "doc_type": "text",
            "status": "imported",
        }

    def enqueue_index_job(self, **kwargs):
        self.index_calls.append(kwargs)
        return {
            "job_id": "idxjob_1",
            "doc_id": kwargs["doc_id"],
            "kb_id": "kb_1",
            "status": "indexing",
            "parse_status": "indexing",
        }

    def get_doc_status(self, doc_id):
        self.status_calls.append(doc_id)
        return {
            "doc_id": doc_id,
            "kb_id": "kb_1",
            "title": "劳动法摘要",
            "doc_type": "text",
            "parse_status": "indexing",
            "chunks": 0,
            "created_at": "2026-04-03T00:00:00+00:00",
            "category": "法条",
            "latest_job": {
                "job_id": "idxjob_1",
                "status": "indexing",
                "attempts": 0,
            },
        }


@contextmanager
def patched_docs_environment(engine: FakeDocsEngine):
    with ExitStack() as stack:
        app.dependency_overrides[require_current_user] = lambda: {"user_id": "user_test", "role": "admin"}
        stack.callback(app.dependency_overrides.clear)
        stack.enter_context(patch("app.main.get_engine", return_value=engine))
        stack.enter_context(patch("app.routers.docs.get_engine", return_value=engine))
        stack.enter_context(patch("app.routers.docs.require_kb_write_access", side_effect=lambda user, kb_id: {"kb_id": kb_id}))
        stack.enter_context(patch("app.routers.docs.require_kb_read_access", side_effect=lambda user, kb_id: {"kb_id": kb_id}))
        stack.enter_context(patch("app.routers.docs.audit_event"))
        yield


class DocsRouterTests(unittest.TestCase):
    def test_import_index_and_status_routes_form_document_closed_loop(self):
        engine = FakeDocsEngine()

        async def run_requests():
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                    import_response = await client.post(
                        "/api/v1/docs/import",
                        files={"file": ("labor.txt", "劳动法条文".encode("utf-8"), "text/plain")},
                        data={"kb_id": "kb_1"},
                    )
                    index_response = await client.post(
                        "/api/v1/docs/doc_1/index",
                        json={
                            "chunk": {"size": 1024, "overlap": 128},
                            "bm25": {"enabled": True},
                            "vector": {"enabled": True, "embed_model": "hash"},
                        },
                    )
                    status_response = await client.get("/api/v1/docs/doc_1/status")
                    return import_response, index_response, status_response

        with patched_docs_environment(engine):
            import_response, index_response, status_response = asyncio.run(run_requests())

        self.assertEqual(import_response.status_code, 200)
        self.assertEqual(index_response.status_code, 200)
        self.assertEqual(status_response.status_code, 200)

        import_data = import_response.json()["data"]
        index_data = index_response.json()["data"]
        status_data = status_response.json()["data"]

        self.assertEqual(import_data["doc_id"], "doc_1")
        self.assertEqual(index_data["job_id"], "idxjob_1")
        self.assertEqual(status_data["latest_job"]["status"], "indexing")
        self.assertEqual(engine.import_calls[0]["kb_id"], "kb_1")
        self.assertEqual(engine.import_calls[0]["content"], "劳动法条文".encode("utf-8"))
        self.assertEqual(engine.index_calls[0]["options"]["chunk"]["size"], 1024)
        self.assertEqual(engine.status_calls, ["doc_1"])

    def test_import_route_rejects_oversized_file(self):
        engine = FakeDocsEngine()

        async def run_request():
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                    return await client.post(
                        "/api/v1/docs/import",
                        files={"file": ("labor.txt", ("a" * (2 * 1024 * 1024)).encode("utf-8"), "text/plain")},
                        data={"kb_id": "kb_1"},
                    )

        with patched_docs_environment(engine), patch("app.routers.docs.settings.MAX_UPLOAD_FILE_SIZE_MB", 1):
            response = asyncio.run(run_request())

        self.assertEqual(response.status_code, 413)
        self.assertIn("上传文件不能超过", response.json()["detail"])
        self.assertEqual(engine.import_calls, [])


if __name__ == "__main__":
    unittest.main()

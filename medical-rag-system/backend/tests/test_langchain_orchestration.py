import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.generator import build_chat_model_runnable
from app.core.langchain_orchestration import HybridRagRetriever, LangChainRagInput, run_langchain_rag


class FakeRepo:
    def __init__(self):
        self.saved_citations = []

    def get_document(self, doc_id, include_text=False):
        return {
            "doc_id": doc_id,
            "title": "中华人民共和国劳动合同法",
            "file_name": "law.md",
            "source_url": "",
            "category": "法条",
        }

    def save_citation(self, citation_id, chunk_id, doc_id, data, created_at, message_id=None):
        self.saved_citations.append(
            {
                "citation_id": citation_id,
                "chunk_id": chunk_id,
                "doc_id": doc_id,
                "data": data,
                "created_at": created_at,
                "message_id": message_id,
            }
        )


class FakeEmbeddingService:
    def describe_runtime(self):
        return {
            "configured_provider": "hash",
            "configured_model": "hash",
            "effective_provider": "hash",
            "effective_model": "hash-256",
            "service_name": "hash-256",
            "fallback_active": False,
            "fallback_reason": None,
        }


class FakeLangChainEngine:
    def __init__(self):
        self.repo = FakeRepo()
        self.bm25_enabled = True
        self.vector_enabled = True
        self.embedding_service = FakeEmbeddingService()
        self.chunk_lookup = {}
        self.chunk_terms = {}
        self._cross_encoder_state = {"model": None, "disabled": False}
        self.cross_encoder_model_name = "cross-encoder/mock"

    def _describe_embedding_runtime(self):
        return self.embedding_service.describe_runtime()

    def _get_kb_chunk_ids(self, kb_id):
        self.last_kb_id = kb_id
        return ["chk_1"]

    def _build_kb_bm25_index(self, kb_id):
        return object(), ["chk_1"]

    def _build_kb_vector_state(self, kb_id):
        return ["chk_1"], np.ones((1, 1), dtype=np.float32)

    def _apply_workflow_category_weights(self, hits, workflow_stage):
        weighted = []
        for hit in hits:
            item = dict(hit)
            item["category_weight"] = 1.2
            weighted.append(item)
        return weighted


class LangChainOrchestrationTests(unittest.TestCase):
    @patch("app.core.rag_engine.rerank", return_value=[
        {
            "chunk_id": "chk_1",
            "doc_id": "doc_1",
            "chunk_text": "劳动者依法享有获得劳动报酬的权利。",
            "rrf": 0.9,
            "bm25": 3.2,
            "vector": 0.88,
            "rerank": 0.95,
            "section": "第一章",
            "article_no": "第一条",
            "page_start": 1,
            "page_end": 1,
        }
    ])
    @patch("app.core.rag_engine.rrf_fusion", return_value=[{"chunk_id": "chk_1", "rrf": 0.9}])
    @patch("app.core.rag_engine.rank_dense", return_value=[{"chunk_id": "chk_1", "score": 0.88}])
    @patch("app.core.rag_engine.rank_bm25", return_value=[{"chunk_id": "chk_1", "score": 3.2}])
    def test_hybrid_retriever_returns_documents_with_expected_metadata(self, *_):
        engine = FakeLangChainEngine()
        retriever = HybridRagRetriever(
            engine=engine,
            kb_id="kb_1",
            bm25_topn=10,
            vector_topn=10,
            fusion_k=60,
            rerank_topk=5,
            rerank_topm=3,
            workflow_stage="issue_identification",
        )

        docs = retriever.invoke("拖欠工资怎么办")

        self.assertEqual(len(docs), 1)
        self.assertEqual(docs[0].page_content, "劳动者依法享有获得劳动报酬的权利。")
        self.assertEqual(docs[0].metadata["chunk_id"], "chk_1")
        self.assertEqual(docs[0].metadata["doc_id"], "doc_1")
        self.assertEqual(docs[0].metadata["section"], "第一章")
        self.assertEqual(docs[0].metadata["article_no"], "第一条")
        self.assertEqual(docs[0].metadata["page_start"], 1)
        self.assertEqual(docs[0].metadata["page_end"], 1)
        self.assertEqual(docs[0].metadata["source_title"], "中华人民共和国劳动合同法")
        self.assertEqual(docs[0].metadata["category_weight"], 1.2)
        self.assertEqual(retriever.consume_last_result()["query"], "拖欠工资怎么办")

    @patch("app.core.langchain_orchestration.generate_answer", return_value="## 结论\n建议先固定工资证据。")
    @patch("app.core.rag_engine.rerank", return_value=[
        {
            "chunk_id": "chk_1",
            "doc_id": "doc_1",
            "chunk_text": "劳动者依法享有获得劳动报酬的权利。",
            "rrf": 0.9,
            "bm25": 3.2,
            "vector": 0.88,
            "rerank": 0.95,
            "section": "第一章",
            "article_no": "第一条",
            "page_start": 1,
            "page_end": 1,
        }
    ])
    @patch("app.core.rag_engine.rrf_fusion", return_value=[{"chunk_id": "chk_1", "rrf": 0.9}])
    @patch("app.core.rag_engine.rank_dense", return_value=[{"chunk_id": "chk_1", "score": 0.88}])
    @patch("app.core.rag_engine.rank_bm25", return_value=[{"chunk_id": "chk_1", "score": 3.2}])
    def test_run_langchain_rag_marks_runtime_backend_and_preserves_evidence(self, *_):
        engine = FakeLangChainEngine()
        result = run_langchain_rag(
            engine,
            LangChainRagInput(
                query="拖欠工资怎么办",
                kb_id="kb_1",
                llm={"provider": "mock"},
                history_messages=[],
                summary_text="",
                case_profile={"matter_type": "labor", "labor": {}, "missing_fields": []},
            ),
        ).to_response()

        self.assertEqual(result["response_mode"], "legal_with_evidence")
        self.assertEqual(result["evidence_count"], 1)
        self.assertEqual(result["debug"]["runtime"]["orchestration_backend"], "langchain")
        self.assertEqual(result["citations"][0]["source"]["title"], "中华人民共和国劳动合同法")
        self.assertEqual(result["debug"]["rerank"][0]["chunk_id"], "chk_1")

    @patch("app.core.generator.ChatOpenAI")
    def test_build_chat_model_runnable_normalizes_deepseek_base_url(self, chat_openai):
        build_chat_model_runnable(
            {
                "provider": "deepseek",
                "model": "deepseek-chat",
                "temperature": 0.2,
                "base_url": "https://api.deepseek.com",
                "api_key": "test-key",
            }
        )

        kwargs = chat_openai.call_args.kwargs
        self.assertEqual(kwargs["base_url"], "https://api.deepseek.com/v1")
        self.assertEqual(kwargs["model"], "deepseek-chat")
        self.assertEqual(kwargs["api_key"], "test-key")

    @patch("app.core.generator.ChatOpenAI")
    def test_build_chat_model_runnable_supports_siliconflow_runtime(self, chat_openai):
        build_chat_model_runnable(
            {
                "provider": "siliconflow",
                "model": "Qwen/Qwen2.5-7B-Instruct",
                "temperature": 0.2,
                "base_url": "https://api.siliconflow.cn",
                "api_key": "sf-test-key",
            }
        )

        kwargs = chat_openai.call_args.kwargs
        self.assertEqual(kwargs["base_url"], "https://api.siliconflow.cn/v1")
        self.assertEqual(kwargs["model"], "Qwen/Qwen2.5-7B-Instruct")
        self.assertEqual(kwargs["api_key"], "sf-test-key")


if __name__ == "__main__":
    unittest.main()

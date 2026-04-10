from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from admin_credentials import resolve_admin_credentials
from api_helpers import (
    DEFAULT_ADMIN_EMAIL,
    DEFAULT_API_BASE,
    DEFAULT_DEMO_KB_NAMES,
    DEMO_DOC_TITLE_HINTS,
    choose_knowledge_base,
    list_documents,
    login,
    load_health,
    normalize_kb_name,
    open_api_client,
)
from experiment_utils import (
    compute_dataset_version,
    load_dataset,
    load_dataset_metadata,
    resolve_relevant_doc_ids,
)


DEFAULT_DATASET_PATH = Path(__file__).resolve().parent / "labor_paper_dataset.json"
DEFAULT_OUTPUT_ROOT = Path(__file__).resolve().parent.parent / "experiment_outputs"
PAPER_KB_NAMES = ("劳动争议论文语料库",)
LABEL_CANDIDATE_SCHEMA_VERSION = "label_candidate_export_v1"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="为评测数据集生成 chunk 标注候选")
    parser.add_argument("--api-base", default=DEFAULT_API_BASE, help="后端 API 地址")
    parser.add_argument("--dataset", default=str(DEFAULT_DATASET_PATH), help="实验数据集路径")
    parser.add_argument("--topk", type=int, default=12, help="每题导出的候选 chunk 数量")
    parser.add_argument("--output-root", default=str(DEFAULT_OUTPUT_ROOT), help="输出目录")
    parser.add_argument("--admin-email", default=DEFAULT_ADMIN_EMAIL, help="管理员邮箱")
    parser.add_argument("--admin-password", default=None, help="管理员密码")
    parser.add_argument("--kb-id", default=None, help="指定知识库 ID")
    parser.add_argument("--kb-profile", choices=["demo", "paper"], default="paper", help="优先选择的知识库 profile")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    dataset_path = Path(args.dataset)
    if not dataset_path.exists():
        print(f"数据集不存在: {dataset_path}")
        sys.exit(1)

    cases = load_dataset(dataset_path)
    dataset_metadata = load_dataset_metadata(dataset_path)
    dataset_version = compute_dataset_version(cases)

    admin_email, admin_password = resolve_admin_credentials(
        args.admin_email,
        args.admin_password,
        purpose="chunk 标注候选生成",
    )

    preferred_kb_names = PAPER_KB_NAMES if args.kb_profile == "paper" else DEFAULT_DEMO_KB_NAMES
    title_hints = () if args.kb_profile == "paper" else DEMO_DOC_TITLE_HINTS

    with open_api_client(args.api_base, timeout=300.0) as client:
        health_payload = load_health(client)
        login(client, email=admin_email, password=admin_password)
        kb = choose_knowledge_base(
            client,
            preferred_kb_id=args.kb_id,
            preferred_names=preferred_kb_names,
            title_hints=title_hints,
        )
        docs = list_documents(client, kb["kb_id"])
        resolved_cases = resolve_relevant_doc_ids(cases, docs)
        doc_title_map = {doc["doc_id"]: doc.get("title", "") for doc in docs}

        output_payload = {
            "schema_version": LABEL_CANDIDATE_SCHEMA_VERSION,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "dataset_version": dataset_version,
            "dataset_metadata": dataset_metadata,
            "knowledge_base": {
                "kb_id": kb["kb_id"],
                "kb_name": normalize_kb_name(kb.get("name"), fallback=kb.get("name") or "知识库"),
            },
            "runtime_profile": health_payload.get("runtime_profile"),
            "topk": args.topk,
            "annotation_template": {
                "accepted_chunk_ids_field": "selected_relevant_chunk_ids",
                "decision_field": "review_decision",
                "notes_field": "review_notes",
            },
            "cases": [],
        }

        for case in resolved_cases:
            try:
                resp = client.post(
                    "/api/v1/retrieve/debug",
                    json={
                        "kb_id": kb["kb_id"],
                        "query": case["query"],
                        "topn": {"bm25": 50, "vector": 50},
                        "fusion": {"method": "rrf", "k": 60},
                        "rerank": {"topk": max(args.topk, 12), "topm": max(args.topk, 12)},
                    },
                )
                resp.raise_for_status()
                body = resp.json()["data"]
                rerank_items = body["rerank"][: args.topk]
            except Exception as exc:
                print(f"生成候选失败: {case['case_id']} - {exc}")
                sys.exit(1)

            output_payload["cases"].append(
                {
                    "case_id": case["case_id"],
                    "query": case["query"],
                    "current_relevant_chunk_ids": case.get("relevant_chunk_ids", []),
                    "current_relevant_doc_ids": case.get("relevant_doc_ids", []),
                    "doc_aliases": case.get("doc_aliases", []),
                    "selected_relevant_chunk_ids": [],
                    "review_decision": "pending",
                    "review_notes": "",
                    "runtime": body.get("runtime"),
                    "candidates": [
                        {
                            "rank": index,
                            "chunk_id": item.get("chunk_id"),
                            "doc_id": item.get("doc_id"),
                            "title": doc_title_map.get(item.get("doc_id"), ""),
                            "article_no": item.get("article_no"),
                            "section": item.get("section"),
                            "scores": {
                                "bm25": item.get("bm25"),
                                "vector": item.get("vector"),
                                "rrf": item.get("rrf"),
                                "rerank": item.get("rerank"),
                            },
                            "snippet": (item.get("chunk_text") or "")[:240],
                        }
                        for index, item in enumerate(rerank_items, start=1)
                    ],
                }
            )

    output_dir = Path(args.output_root)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"label_candidates_{dataset_version}.json"
    output_path.write_text(json.dumps(output_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"标注候选已生成: {output_path}")


if __name__ == "__main__":
    main()

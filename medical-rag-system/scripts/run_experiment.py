from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from admin_credentials import resolve_admin_credentials
from api_helpers import (
    DEFAULT_ADMIN_EMAIL,
    DEFAULT_API_BASE,
    DEFAULT_DEMO_KB_NAMES,
    choose_knowledge_base,
    DEMO_DOC_TITLE_HINTS,
    list_documents,
    login,
    load_health,
    normalize_kb_name,
    open_api_client,
)
from experiment_utils import (
    RETRIEVAL_REPORT_SCHEMA_VERSION,
    aggregate_group_metrics,
    build_repeated_runs_markdown,
    compute_corpus_version_from_docs,
    compute_dataset_version,
    load_dataset,
    load_dataset_metadata,
    resolve_relevant_doc_ids,
    write_run_artifacts,
)


DEFAULT_DATASET_PATH = Path(__file__).resolve().parent / "labor_special_dataset.json"
DEFAULT_OUTPUT_ROOT = Path(__file__).resolve().parent.parent / "experiment_outputs"
DEFAULT_LATEST_REPORT = Path(__file__).resolve().parent.parent / "docs" / "labor-retrieval-benchmark.md"
DEFAULT_LATEST_JSON = Path(__file__).resolve().parent.parent / "docs" / "labor-retrieval-benchmark.json"
PAPER_KB_NAMES = ("劳动争议论文语料库",)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="运行可重复的四组检索对比实验并归档结果")
    parser.add_argument("--api-base", default=DEFAULT_API_BASE, help="后端 API 地址")
    parser.add_argument("--dataset", default=str(DEFAULT_DATASET_PATH), help="实验数据集路径")
    parser.add_argument("--output-root", default=str(DEFAULT_OUTPUT_ROOT), help="实验结果归档目录")
    parser.add_argument("--latest-report", default=str(DEFAULT_LATEST_REPORT), help="聚合 Markdown 报告输出路径")
    parser.add_argument("--latest-json", default=str(DEFAULT_LATEST_JSON), help="聚合 JSON 报告输出路径")
    parser.add_argument("--repeat", type=int, default=3, help="重复运行次数")
    parser.add_argument("--admin-email", default=DEFAULT_ADMIN_EMAIL, help="管理员邮箱")
    parser.add_argument("--admin-password", default=None, help="管理员密码")
    parser.add_argument("--kb-id", default=None, help="指定实验知识库 ID")
    parser.add_argument("--kb-profile", choices=["demo", "paper"], default="demo", help="优先选择的知识库 profile")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.repeat <= 0:
        print("repeat 必须大于 0")
        sys.exit(1)

    dataset_path = Path(args.dataset)
    if not dataset_path.exists():
        print(f"数据集不存在: {dataset_path}")
        sys.exit(1)

    raw_cases = load_dataset(dataset_path)
    dataset_metadata = load_dataset_metadata(dataset_path)
    dataset_version = compute_dataset_version(raw_cases)
    print(f"加载 {len(raw_cases)} 条实验样本，dataset_version={dataset_version}")

    admin_email, admin_password = resolve_admin_credentials(
        args.admin_email,
        args.admin_password,
        purpose="四组检索对比实验",
    )

    with open_api_client(args.api_base, timeout=600.0) as client:
        health_payload = load_health(client)
        login(client, email=admin_email, password=admin_password)
        preferred_kb_names = PAPER_KB_NAMES if args.kb_profile == "paper" else DEFAULT_DEMO_KB_NAMES
        title_hints = () if args.kb_profile == "paper" else DEMO_DOC_TITLE_HINTS
        kb = choose_knowledge_base(
            client,
            preferred_kb_id=args.kb_id,
            preferred_names=preferred_kb_names,
            title_hints=title_hints,
        )
        docs = list_documents(client, kb["kb_id"])

        resolved_cases = resolve_relevant_doc_ids(raw_cases, docs)
        unresolved = [case for case in resolved_cases if not case["relevant_doc_ids"] and not case["relevant_chunk_ids"]]
        if unresolved:
            print("以下样本未能解析出 relevant_doc_ids，且没有 chunk 标注，实验会失真：")
            for case in unresolved:
                print(f"  - {case['case_id']}: {case['query']}")
            sys.exit(1)

        run_payloads = []
        output_root = Path(args.output_root)
        for index in range(args.repeat):
            try:
                run_resp = client.post(
                    "/api/v1/experiments/run",
                    json={
                        "kb_id": kb["kb_id"],
                        "dataset": [
                            {
                                "case_id": case["case_id"],
                                "query": case["query"],
                                "relevant_doc_ids": case["relevant_doc_ids"],
                                "relevant_chunk_ids": case["relevant_chunk_ids"],
                                "notes": case.get("notes"),
                            }
                            for case in resolved_cases
                        ],
                        "dataset_version": dataset_version,
                        "topn": {"bm25": 50, "vector": 50},
                        "fusion": {"method": "rrf", "k": 60},
                        "rerank": {"topk": 30, "topm": 8},
                    },
                )
                run_resp.raise_for_status()
                run_payload = run_resp.json()["data"]
            except Exception as exc:
                print(f"第 {index + 1} 次实验运行失败: {exc}")
                if getattr(exc, "response", None) is not None:
                    print(exc.response.text[:1500])
                sys.exit(1)

            output_dir = write_run_artifacts(run_payload, output_root)
            run_payloads.append(run_payload)
            print(f"[{index + 1}/{args.repeat}] run_id={run_payload['run_id']} -> {output_dir}")

        aggregated_metrics = aggregate_group_metrics(run_payloads)
        latest_config = run_payloads[-1].get("config", {}) if run_payloads else {}
        latest_markdown = build_repeated_runs_markdown(
            title="劳动争议四组检索对比实验报告",
            kb_name=normalize_kb_name(kb.get("name"), fallback=kb.get("name") or "知识库"),
            kb_id=kb["kb_id"],
            dataset_size=len(raw_cases),
            dataset_version=dataset_version,
            dataset_metadata=dataset_metadata,
            corpus_version=latest_config.get("corpus_version", "unknown"),
            chunk_strategy_version=latest_config.get("chunk_strategy_version", "unknown"),
            repeat=args.repeat,
            runtime_profile_label=(health_payload.get("runtime_profile") or {}).get("label"),
            runtime_embedding=(health_payload.get("runtime_profile") or {}).get("configured_embedding_provider"),
            runtime_rerank=(health_payload.get("runtime_profile") or {}).get("configured_rerank_provider"),
            embedding_runtime={
                "effective_provider": latest_config.get("embedding_provider"),
                "effective_model": latest_config.get("embedding_model"),
                "fallback_active": latest_config.get("embedding_fallback_active", False),
            },
            rerank_runtime={
                "effective_provider": latest_config.get("rerank_provider"),
                "effective_model": latest_config.get("rerank_model"),
                "fallback_active": latest_config.get("rerank_fallback_active", False),
            },
            aggregated_metrics=aggregated_metrics,
            run_ids=[payload["run_id"] for payload in run_payloads],
        )

        latest_report_path = Path(args.latest_report)
        latest_report_path.parent.mkdir(parents=True, exist_ok=True)
        latest_report_path.write_text(latest_markdown, encoding="utf-8")

        latest_json_path = Path(args.latest_json)
        latest_json_path.parent.mkdir(parents=True, exist_ok=True)
        latest_json_path.write_text(
            json.dumps(
                {
                    "schema_version": RETRIEVAL_REPORT_SCHEMA_VERSION,
                    "kb": {
                        "kb_id": kb["kb_id"],
                        "kb_name": normalize_kb_name(kb.get("name"), fallback=kb.get("name") or "知识库"),
                    },
                    "dataset_version": dataset_version,
                    "dataset_size": len(raw_cases),
                    "dataset_metadata": dataset_metadata,
                    "corpus_version": compute_corpus_version_from_docs(docs),
                    "chunk_strategy_version": latest_config.get("chunk_strategy_version", "unknown"),
                    "repeat": args.repeat,
                    "runtime_profile": health_payload.get("runtime_profile"),
                    "embedding_runtime": {
                        "effective_provider": latest_config.get("embedding_provider"),
                        "effective_model": latest_config.get("embedding_model"),
                        "configured_provider": latest_config.get("embedding_configured_provider"),
                        "configured_model": latest_config.get("embedding_configured_model"),
                        "fallback_active": latest_config.get("embedding_fallback_active", False),
                        "fallback_reason": latest_config.get("embedding_fallback_reason"),
                    },
                    "rerank_runtime": {
                        "effective_provider": latest_config.get("rerank_provider"),
                        "effective_model": latest_config.get("rerank_model"),
                        "configured_provider": latest_config.get("rerank_configured_provider"),
                        "configured_model": latest_config.get("rerank_configured_model"),
                        "fallback_active": latest_config.get("rerank_fallback_active", False),
                        "fallback_reason": latest_config.get("rerank_fallback_reason"),
                    },
                    "aggregated_metrics": aggregated_metrics,
                    "run_ids": [payload["run_id"] for payload in run_payloads],
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    for group_name in ("bm25_only", "vector_only", "hybrid_no_rerank", "hybrid_rerank"):
        group_metrics = aggregated_metrics.get(group_name, {})
        recall = group_metrics.get("recall@5", {})
        hit = group_metrics.get("hit@5", {})
        mrr = group_metrics.get("mrr", {})
        print(
            f"{group_name:<18} Recall@5={recall.get('mean', 0):.4f}±{recall.get('std', 0):.4f} "
            f"Hit@5={hit.get('mean', 0):.4f}±{hit.get('std', 0):.4f} "
            f"MRR={mrr.get('mean', 0):.4f}±{mrr.get('std', 0):.4f}"
        )
    print(f"聚合报告: {latest_report_path}")
    print(f"聚合 JSON: {latest_json_path}")


if __name__ == "__main__":
    main()

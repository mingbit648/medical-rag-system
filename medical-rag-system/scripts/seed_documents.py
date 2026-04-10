from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import httpx

from admin_credentials import resolve_admin_credentials
from api_helpers import (
    DEFAULT_ADMIN_EMAIL,
    DEFAULT_API_BASE,
    create_or_get_knowledge_base,
    enqueue_index_job,
    import_document_file,
    login,
    open_api_client,
    update_document_category,
    wait_for_document_status,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DEMO_DOCS_DIR = REPO_ROOT / "docs" / "labor-demo-kb"
DEFAULT_PAPER_DOCS_ENV = "LEGAL_RAG_PAPER_DOCS_DIR"
DEFAULT_PAPER_DOCS_CANDIDATES = (
    REPO_ROOT.parent / "国家法律法规数据",
    REPO_ROOT.parent / "medical-rag-materials-archive" / "国家法律法规数据",
)
DEFAULT_DEMO_KB_NAME = "劳动争议演示库-v2"
DEFAULT_PAPER_KB_NAME = "劳动争议论文语料库"
SUPPORTED_PATTERNS = ("*.md", "*.txt", "*.docx", "*.pdf", "*.html", "*.htm")
EXCLUDED_FILE_NAMES = {"README.md", "manifest.json"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="批量导入法律文档并建立索引")
    parser.add_argument("--profile", choices=["demo", "paper", "custom"], default="demo", help="导入预设")
    parser.add_argument("--api-base", default=DEFAULT_API_BASE, help="后端 API 地址")
    parser.add_argument("--admin-email", default=DEFAULT_ADMIN_EMAIL, help="管理员邮箱")
    parser.add_argument("--admin-password", default=None, help="管理员密码")
    parser.add_argument("--kb-id", default=None, help="指定知识库 ID")
    parser.add_argument("--kb-name", default=None, help="若不存在则自动创建该知识库")
    parser.add_argument("--kb-description", default=None, help="知识库描述")
    parser.add_argument("--docs-dir", default=None, help="文档目录；profile=custom 时必填")
    parser.add_argument("--paper-scope", choices=["labor", "full"], default="full", help="论文语料范围")
    parser.add_argument("--chunk-size", type=int, default=800, help="分块大小")
    parser.add_argument("--chunk-overlap", type=int, default=200, help="分块重叠")
    parser.add_argument("--overwrite", action="store_true", help="遇到重复文档时覆盖已有文档")
    return parser.parse_args()


def resolve_default_paper_docs_dir() -> Path:
    env_value = (os.getenv(DEFAULT_PAPER_DOCS_ENV) or "").strip()
    if env_value:
        return Path(env_value)
    for candidate in DEFAULT_PAPER_DOCS_CANDIDATES:
        if candidate.exists():
            return candidate
    return DEFAULT_PAPER_DOCS_CANDIDATES[0]


def resolve_docs_dir(args: argparse.Namespace) -> list[Path]:
    if args.docs_dir:
        root = Path(args.docs_dir)
        if args.profile == "custom":
            return [root]
        return [root]
    if args.profile == "demo":
        return [DEFAULT_DEMO_DOCS_DIR]
    paper_root = resolve_default_paper_docs_dir()
    if args.profile == "paper" and args.paper_scope == "labor":
        return [paper_root / "劳动领域"]
    if args.profile == "paper":
        return [paper_root / "劳动领域", paper_root / "非劳动领域"]
    raise ValueError("profile=custom 时必须显式提供 --docs-dir")


def resolve_kb_name(args: argparse.Namespace) -> str:
    if args.kb_name:
        return args.kb_name
    if args.profile == "paper":
        return DEFAULT_PAPER_KB_NAME
    return DEFAULT_DEMO_KB_NAME


def collect_files(roots: list[Path]) -> list[Path]:
    files: list[Path] = []
    for root in roots:
        if not root.exists():
            raise FileNotFoundError(f"文档目录不存在: {root}")
        for pattern in SUPPORTED_PATTERNS:
            files.extend(root.rglob(pattern))
    unique_files = sorted({file.resolve() for file in files if file.is_file() and file.name not in EXCLUDED_FILE_NAMES})
    return unique_files


def infer_category(file_path: Path, *, profile: str) -> str | None:
    if profile == "demo":
        parts = file_path.stem.split("-")
        if len(parts) >= 3:
            return parts[1].strip() or None
        return None
    parent_names = {parent.name for parent in file_path.parents}
    if "劳动领域" in parent_names:
        return "劳动法规"
    if "非劳动领域" in parent_names:
        return "非劳动法规"
    return None


def handle_duplicate(exc: httpx.HTTPStatusError) -> dict[str, Any] | None:
    if exc.response is None or exc.response.status_code != 409:
        raise exc
    detail = exc.response.json().get("detail") or {}
    return detail.get("existing_doc")


def import_one(
    client: httpx.Client,
    *,
    file_path: Path,
    kb_id: str,
    category: str | None,
    chunk_size: int,
    chunk_overlap: int,
    overwrite: bool,
) -> dict[str, Any]:
    existing_doc = None
    try:
        imported = import_document_file(client, kb_id=kb_id, file_path=file_path)
    except httpx.HTTPStatusError as exc:
        existing_doc = handle_duplicate(exc)
        if not existing_doc or not overwrite:
            return {
                "file": file_path.name,
                "success": False,
                "skipped": existing_doc is not None,
                "doc_id": existing_doc.get("doc_id") if existing_doc else None,
                "title": existing_doc.get("title") if existing_doc else None,
                "error": f"重复文档，已跳过《{existing_doc.get('title') or file_path.name}》" if existing_doc else str(exc),
            }
        imported = import_document_file(
            client,
            kb_id=kb_id,
            file_path=file_path,
            overwrite_doc_id=existing_doc["doc_id"],
        )

    enqueue_index_job(client, doc_id=imported["doc_id"], chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    status = wait_for_document_status(client, doc_id=imported["doc_id"])
    if category:
        update_document_category(client, doc_id=imported["doc_id"], category=category)
    return {
        "file": file_path.name,
        "success": status.get("parse_status") == "indexed",
        "skipped": False,
        "doc_id": imported["doc_id"],
        "title": imported["title"],
        "category": category,
        "parse_status": status.get("parse_status"),
        "latest_job": status.get("latest_job"),
    }


def main() -> None:
    args = parse_args()
    doc_roots = resolve_docs_dir(args)
    files = collect_files(doc_roots)
    if not files:
        raise SystemExit("未找到可导入文件")

    admin_email, admin_password = resolve_admin_credentials(
        args.admin_email,
        args.admin_password,
        purpose="语料导入",
    )

    with open_api_client(args.api_base, timeout=120.0) as client:
        login(client, email=admin_email, password=admin_password)
        kb = (
            {"kb_id": args.kb_id, "name": args.kb_name or args.kb_id}
            if args.kb_id
            else create_or_get_knowledge_base(
                client,
                name=resolve_kb_name(args),
                description=args.kb_description
                or ("毕业设计答辩演示语料" if args.profile == "demo" else "毕业设计论文实验语料"),
            )
        )

        print(f"目标知识库: {kb['name']} ({kb['kb_id']})")
        print(f"导入文件数: {len(files)}")
        for file_path in files:
            print(f"- {file_path}")

        results = []
        for index, file_path in enumerate(files, start=1):
            category = infer_category(file_path, profile=args.profile)
            print(f"[{index}/{len(files)}] 导入 {file_path.name}")
            result = import_one(
                client,
                file_path=file_path,
                kb_id=kb["kb_id"],
                category=category,
                chunk_size=args.chunk_size,
                chunk_overlap=args.chunk_overlap,
                overwrite=args.overwrite,
            )
            results.append(result)
            status_text = "成功" if result["success"] else "跳过" if result.get("skipped") else "失败"
            print(f"  -> {status_text}: {result.get('title') or result['file']}")

    success_count = sum(1 for item in results if item["success"])
    skipped_count = sum(1 for item in results if item.get("skipped"))
    failure_count = len(results) - success_count - skipped_count

    print("\n导入完成")
    print(f"- 成功: {success_count}")
    print(f"- 跳过: {skipped_count}")
    print(f"- 失败: {failure_count}")


if __name__ == "__main__":
    main()

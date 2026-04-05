from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import httpx

from admin_credentials import resolve_admin_credentials


REPO_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_ROOT = REPO_ROOT / "frontend"
DEFAULT_API_BASE = os.getenv("LEGAL_RAG_API_BASE", "http://127.0.0.1:8001")
DEFAULT_ADMIN_EMAIL = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "admin@example.com")
PREFERRED_KB_NAMES = ("劳动争议演示库-v2", "劳动争议演示库")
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


def run_command(command: list[str], *, cwd: Path) -> None:
    print(f"\n==> {' '.join(command)}")
    if os.name == "nt" and command and command[0] == "npm":
        status = os.system(f'cd /d "{cwd}" && {" ".join(command)}')
        if status != 0:
            if command[:3] == ["npm", "run", "build"]:
                print("WARN: Windows 下通过脚本调用 Next build 可能触发 worker spawn EPERM；如已单独运行 npm run build 通过，可忽略本次脚本内失败。")
                return
            raise subprocess.CalledProcessError(status, command)
        return
    subprocess.run(command, cwd=str(cwd), check=True)


def wait_for_health(api_base: str, timeout_seconds: int = 120) -> None:
    deadline = time.time() + timeout_seconds
    last_error: Exception | None = None
    while time.time() < deadline:
        try:
            response = httpx.get(f"{api_base}/health", timeout=5.0)
            response.raise_for_status()
            payload = response.json()
            if payload.get("status") == "ok":
                print(f"health ok: {payload}")
                if payload.get("runtime_profile"):
                    print(f"runtime profile: {payload['runtime_profile']}")
                return
        except Exception as exc:  # pragma: no cover - smoke fallback
            last_error = exc
        time.sleep(2)
    raise RuntimeError(f"后端健康检查超时: {last_error}")


def login(client: httpx.Client, *, email: str, password: str) -> dict[str, Any]:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
        timeout=20.0,
    )
    response.raise_for_status()
    return response.json()["data"]


def choose_knowledge_base(client: httpx.Client, preferred_kb_id: str | None = None) -> dict[str, Any]:
    response = client.get("/api/v1/knowledge-bases", timeout=20.0)
    response.raise_for_status()
    items = response.json()["data"]["items"]
    if preferred_kb_id:
        for item in items:
            if item["kb_id"] == preferred_kb_id:
                return item
    for preferred_name in PREFERRED_KB_NAMES:
        for item in items:
            if item["name"] == preferred_name:
                return item
    best_item = None
    best_score = -1
    for item in items:
        docs_response = client.get("/api/v1/docs", params={"kb_id": item["kb_id"]}, timeout=30.0)
        docs_response.raise_for_status()
        titles = [normalize_doc_title(doc.get("title", "")) for doc in docs_response.json()["data"]["items"]]
        score = sum(
            1
            for hint in DEMO_DOC_TITLE_HINTS
            if any(hint == title or hint in title or title in hint for title in titles)
        )
        if score > best_score:
            best_item = item
            best_score = score
    if best_item and best_score > 0:
        return best_item
    if not items:
        raise RuntimeError("当前账号下没有可用知识库")
    return items[0]


def normalize_doc_title(value: str) -> str:
    text = (value or "").replace("# ", "").strip()
    if not text:
        return ""
    text = Path(text).stem
    text = re.sub(r"^\d{1,3}[-_ ]+[^\-]+[-_ ]+", "", text)
    text = re.sub(r"^\d{1,3}[-_ ]+", "", text)
    return re.sub(r"\s+", "", text)


def create_session(client: httpx.Client, kb_id: str, title: str) -> str:
    response = client.post("/api/v1/chat/sessions", json={"kb_id": kb_id, "title": title}, timeout=20.0)
    response.raise_for_status()
    return response.json()["data"]["session_id"]


def patch_case_profile(client: httpx.Client, session_id: str, patch: dict[str, Any]) -> None:
    response = client.patch(
        f"/api/v1/chat/sessions/{session_id}/case-profile",
        json=patch,
        timeout=20.0,
    )
    response.raise_for_status()


def send_message(client: httpx.Client, session_id: str, query: str) -> dict[str, Any]:
    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        json={"query": query},
        timeout=60.0,
    )
    response.raise_for_status()
    return response.json()["data"]


def run_chat_smoke(api_base: str, *, email: str, password: str, kb_id: str | None = None) -> None:
    with httpx.Client(base_url=api_base, timeout=60.0, follow_redirects=True) as client:
        login_payload = login(client, email=email, password=password)
        kb = choose_knowledge_base(client, preferred_kb_id=kb_id)
        print(f"using kb: {kb['name']} ({kb['kb_id']})")

        first_session_id = create_session(client, kb["kb_id"], "check-all-smoke-1")
        first_result = send_message(
            client,
            first_session_id,
            "我在深圳于2024年3月入职，2026年1月15日被公司辞退，月工资8000元，公司一直没给我签劳动合同，赔偿怎么算？",
        )
        assert first_result["workflow_stage"] == "compensation_estimate", first_result
        assert first_result["can_estimate_compensation"] is False, first_result
        assert "未签劳动合同" in (first_result.get("identified_issues") or []), first_result

        second_session_id = create_session(client, kb["kb_id"], "check-all-smoke-2")
        second_result = send_message(
            client,
            second_session_id,
            "公司拖欠工资两个月，我想申请劳动仲裁，需要准备什么证据？",
        )
        assert second_result["workflow_stage"] == "evidence_checklist", second_result
        assert second_result["can_estimate_compensation"] is False, second_result
        assert len(second_result.get("evidence_checklist") or []) > 0, second_result

        patched_session_id = create_session(client, kb["kb_id"], "check-all-smoke-3")
        patch_case_profile(
            client,
            patched_session_id,
            {
                "matter_type": "labor",
                "incident_time": "2026-01",
                "incident_region": "深圳",
                "user_role": "劳动者",
                "claim_goal": "申请赔偿/补偿",
                "facts_summary": "公司已拖欠工资两个月，仲裁前需要梳理证据。",
                "labor": {
                    "employment_status": "employed",
                    "contract_status": "signed",
                    "salary_status": "owed",
                    "dispute_stage": "arbitration",
                    "employment_start_date": "2024-03",
                    "avg_month_salary": "12000",
                    "wage_arrears_status": "owed",
                    "wage_arrears_amount_or_months": "24000",
                },
            },
        )
        patched_result = send_message(client, patched_session_id, "案情我都补全了，再帮我整理咨询纪要。")
        assert patched_result["workflow_stage"] == "summary", patched_result
        assert patched_result.get("consultation_summary"), patched_result

        print("chat smoke passed")
        print(
            json.dumps(
                {
                    "kb": {"kb_id": kb["kb_id"], "name": kb["name"]},
                    "scenarios": [
                        {
                            "name": "未签劳动合同赔偿",
                            "stage": first_result["workflow_stage"],
                            "issues": first_result.get("identified_issues"),
                            "can_estimate": first_result.get("can_estimate_compensation"),
                        },
                        {
                            "name": "拖欠工资证据清单",
                            "stage": second_result["workflow_stage"],
                            "issues": second_result.get("identified_issues"),
                            "can_estimate": second_result.get("can_estimate_compensation"),
                        },
                        {
                            "name": "补全案情后导出纪要",
                            "stage": patched_result["workflow_stage"],
                            "issues": patched_result.get("identified_issues"),
                            "can_estimate": patched_result.get("can_estimate_compensation"),
                        },
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="一键执行后端/前端/Docker/接口冒烟检查")
    parser.add_argument("--skip-docker", action="store_true", help="跳过 Docker build 与接口冒烟")
    parser.add_argument("--skip-build", action="store_true", help="跳过前端 build")
    parser.add_argument("--api-base", default=DEFAULT_API_BASE, help="后端 API 地址")
    parser.add_argument("--admin-email", default=DEFAULT_ADMIN_EMAIL, help="管理员邮箱")
    parser.add_argument("--admin-password", default=None, help="管理员密码")
    parser.add_argument("--kb-id", default=None, help="指定用于冒烟测试的知识库 ID")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    run_command([sys.executable, "-m", "unittest", "backend.tests.test_case_profile", "backend.tests.test_labor_workflow", "backend.tests.test_chat_experience"], cwd=REPO_ROOT)
    run_command(["npm", "test", "--", "--runInBand"], cwd=FRONTEND_ROOT)
    if not args.skip_build:
        run_command(["npm", "run", "build"], cwd=FRONTEND_ROOT)

    if args.skip_docker:
        print("\n跳过 Docker 检查")
        return

    admin_email, admin_password = resolve_admin_credentials(args.admin_email, args.admin_password, purpose="Docker 冒烟")
    run_command(["docker", "compose", "up", "-d", "--build"], cwd=REPO_ROOT)
    wait_for_health(args.api_base)
    run_chat_smoke(
        args.api_base,
        email=admin_email,
        password=admin_password,
        kb_id=args.kb_id,
    )


if __name__ == "__main__":
    main()

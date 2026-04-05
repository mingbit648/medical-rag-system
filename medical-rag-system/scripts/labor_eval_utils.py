from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from experiment_utils import compute_dataset_version


REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = REPO_ROOT / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.labor_workflow import ISSUE_LABELS


DEFAULT_DATASET_PATH = REPO_ROOT / "scripts" / "labor_special_dataset.json"


def load_labor_cases(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    cases_raw = payload.get("dataset", payload) if isinstance(payload, dict) else payload
    return list(cases_raw)


def compute_labor_dataset_version(cases: list[dict[str, Any]]) -> str:
    normalized_cases: list[dict[str, Any]] = []
    for index, case in enumerate(cases, start=1):
        normalized_cases.append(
            {
                "case_id": case.get("case_id") or f"case_{index:02d}",
                "query": case["query"],
                "relevant_doc_ids": list(case.get("relevant_doc_ids", [])),
                "relevant_chunk_ids": list(case.get("relevant_chunk_ids", [])),
                "expected_workflow_stage": case.get("expected_workflow_stage"),
                "expected_issue_codes": list(case.get("expected_issue_codes", [])),
                "expected_can_estimate_compensation": case.get("expected_can_estimate_compensation"),
                "notes": case.get("notes"),
            }
        )
    return compute_dataset_version(normalized_cases)


def issue_codes_to_labels(issue_codes: list[str]) -> list[str]:
    return sorted(ISSUE_LABELS[code] for code in issue_codes if code in ISSUE_LABELS)


def normalize_issue_labels(issue_labels: list[str] | None) -> list[str]:
    return sorted({item for item in (issue_labels or []) if item})


def summarize_boolean_accuracy(details: list[dict[str, Any]], key: str) -> float:
    total = max(1, len(details))
    matched = sum(1 for item in details if item.get(key))
    return round(matched / total, 4)


def build_failure_examples(details: list[dict[str, Any]], *keys: str) -> list[dict[str, Any]]:
    return [item for item in details if any(not item.get(key) for key in keys)]

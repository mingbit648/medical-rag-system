from __future__ import annotations

import subprocess
import sys
from pathlib import Path


SCRIPT_ROOT = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_ROOT.parent


def main() -> None:
    subprocess.run(
        [
            sys.executable,
            str(SCRIPT_ROOT / "run_experiment.py"),
            "--dataset",
            str(SCRIPT_ROOT / "labor_paper_dataset.json"),
            "--output-root",
            str(REPO_ROOT / "experiment_outputs" / "paper"),
            "--latest-report",
            str(REPO_ROOT / "docs" / "paper-labor-retrieval-benchmark.md"),
            "--latest-json",
            str(REPO_ROOT / "docs" / "paper-labor-retrieval-benchmark.json"),
            "--kb-profile",
            "paper",
            *sys.argv[1:],
        ],
        check=True,
    )


if __name__ == "__main__":
    main()

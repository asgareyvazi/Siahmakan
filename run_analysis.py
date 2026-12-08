#!/usr/bin/env python3
"""Run the Siah Makan DDR analytics pipeline from the repository root.

The source XLSX workbooks are treated as read-only inputs. By default the
runner rebuilds every derived dataset, report, chart, presentation, dashboard
and QA register. Use --qa-only to validate the committed outputs without
re-reading the large workbooks.
"""
from __future__ import annotations

import argparse
import csv
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT / "Siahmakan_Analysis" / "05_Analysis_Scripts"
QA_CSV = ROOT / "Siahmakan_Analysis" / "06_QA_Reports" / "qa_checks.csv"
SOURCE_FILES = ("SI 06.xlsx", "SI 07.xlsx", "SI 08.xlsx", "SI 09.xlsx")

BUILD_STEPS = (
    ("Extract DDR workbooks", "extract_ddrs.py"),
    ("Calculate engineering KPIs", "analyse_wells.py"),
    ("Build project overview", "build_overview.py"),
    ("Build engineering figures", "build_figures.py"),
    ("Build specialist figures", "build_figures_templates.py"),
    ("Build per-well reports", "build_well_reports.py"),
    ("Build field comparison", "build_comparison.py"),
    ("Build presentation", "build_deck.py"),
    ("Build Excel dashboard", "build_dashboard_xlsx.py"),
)

QA_STEPS = (
    ("Run numeric QA", "run_qa.py"),
    ("Check language and OOXML", "qa_language.py"),
    ("Check slide geometry", "qa_deck.py"),
    ("Check figure geometry", "qa_figures.py"),
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build or validate the Siah Makan drilling analysis package."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--qa-only",
        action="store_true",
        help="Run QA against committed outputs; do not rebuild deliverables.",
    )
    mode.add_argument(
        "--build-only",
        action="store_true",
        help="Rebuild deliverables but skip QA.",
    )
    return parser.parse_args()


def require_sources() -> None:
    missing = [name for name in SOURCE_FILES if not (ROOT / name).is_file()]
    if missing:
        raise SystemExit("Missing source workbook(s): " + ", ".join(missing))


def run_step(number: int, total: int, label: str, script: str) -> None:
    path = SCRIPTS / script
    if not path.is_file():
        raise SystemExit(f"Pipeline script not found: {path}")
    started = time.monotonic()
    print(f"[{number}/{total}] {label}: {script}", flush=True)
    subprocess.run([sys.executable, str(path)], cwd=ROOT, check=True)
    print(f"      completed in {time.monotonic() - started:.1f}s", flush=True)


def fail_on_numeric_qa() -> None:
    """run_qa.py writes evidence but does not itself return a failing status."""
    if not QA_CSV.is_file():
        raise SystemExit(f"Numeric QA output was not created: {QA_CSV}")
    with QA_CSV.open(encoding="utf-8", newline="") as handle:
        failures = [row for row in csv.DictReader(handle) if row["status"] == "FAIL"]
    if failures:
        print("Numeric QA failures:", file=sys.stderr)
        for row in failures:
            print(f"  - {row['check']}: {row['detail']}", file=sys.stderr)
        raise SystemExit(1)


def main() -> int:
    args = parse_args()
    steps = []
    if not args.qa_only:
        require_sources()
        steps.extend(BUILD_STEPS)
    if not args.build_only:
        steps.extend(QA_STEPS)

    for index, (label, script) in enumerate(steps, start=1):
        run_step(index, len(steps), label, script)
        if script == "run_qa.py":
            fail_on_numeric_qa()

    print("Pipeline completed successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

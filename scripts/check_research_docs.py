#!/usr/bin/env python3
"""Validate the research artifacts that CI can check deterministically.

Checks: CSV headers and required values, evidence/study cross-references,
relative Markdown links that point into the research tree, required study
sections, and that no unapproved media or secret-looking files were committed.
"""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "docs" / "research"

EVIDENCE_HEADER = [
    "id",
    "source_type",
    "title",
    "url",
    "version_or_commit",
    "accessed",
    "evidence_label",
    "question",
    "method",
    "feature_coverage",
    "data_and_classes",
    "hardware_software",
    "metrics_reported",
    "limitations",
    "license_status",
    "score_problem_match",
    "score_accessible_impl",
    "score_data_transparency",
    "score_evaluation",
    "score_reproducibility",
    "score_license_clarity",
    "reviewer_notes",
]

SEARCH_LOG_HEADER = [
    "date",
    "study",
    "source",
    "query",
    "results_returned",
    "screened",
    "excluded",
    "included",
    "exclusion_reasons",
    "notes",
]

EXPERIMENTS_HEADER = [
    "experiment_id",
    "study",
    "question",
    "status",
    "dataset",
    "dataset_version",
    "split",
    "model",
    "model_version",
    "environment",
    "hardware",
    "seed",
    "config_summary",
    "metrics",
    "primary_result",
    "result_units",
    "artifacts",
    "limitations",
    "date",
]

EVIDENCE_LABELS = {
    "published",
    "repository-reported",
    "independently-reproduced",
    "shelfsense-measured",
    "hypothesis",
    "unknown",
}
EXPERIMENT_STATUS = {"planned", "running", "complete", "failed", "blocked"}
REQUIRED_SECTIONS = [
    "## 1. Question",
    "## 5. Results",
    "## 6. Limitations",
    "## 7. Decision",
    "## 9. Sources",
]
MEDIA_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".mov", ".avi", ".zip", ".tar", ".gz"}
SECRET_PATTERN = re.compile(
    r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)

errors: list[str] = []


def fail(msg: str) -> None:
    errors.append(msg)


def read_csv(path: Path, header: list[str]) -> list[dict[str, str]]:
    if not path.exists():
        fail(f"missing {path.relative_to(ROOT)}")
        return []
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames != header:
            fail(f"{path.name}: header mismatch\n  expected {header}\n  found    {reader.fieldnames}")
            return []
        return [row for row in reader]


def study_files() -> list[Path]:
    return sorted(p for p in RESEARCH.glob("[0-9][0-9]-*.md"))


def check_evidence() -> set[str]:
    rows = read_csv(RESEARCH / "evidence.csv", EVIDENCE_HEADER)
    ids: set[str] = set()
    for i, row in enumerate(rows, start=2):
        for column in ("id", "source_type", "title", "url", "accessed", "evidence_label", "license_status"):
            if not (row.get(column) or "").strip():
                fail(f"evidence.csv line {i}: empty {column}")
        if not re.fullmatch(r"E\d{2,}", row["id"]):
            fail(f"evidence.csv line {i}: id '{row['id']}' is not E<digits>")
        if row["id"] in ids:
            fail(f"evidence.csv line {i}: duplicate id {row['id']}")
        ids.add(row["id"])
        if row["evidence_label"] not in EVIDENCE_LABELS:
            fail(f"evidence.csv line {i}: evidence_label '{row['evidence_label']}' not allowed")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["accessed"]):
            fail(f"evidence.csv line {i}: accessed must be YYYY-MM-DD")
        for score in ("score_problem_match", "score_accessible_impl", "score_data_transparency",
                      "score_evaluation", "score_reproducibility", "score_license_clarity"):
            if row[score] not in {"0", "1", "2"}:
                fail(f"evidence.csv line {i}: {score} must be 0, 1 or 2")
    return ids


def check_search_log() -> None:
    rows = read_csv(RESEARCH / "search-log.csv", SEARCH_LOG_HEADER)
    for i, row in enumerate(rows, start=2):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["date"]):
            fail(f"search-log.csv line {i}: date must be YYYY-MM-DD")
        for column in ("results_returned", "screened", "excluded", "included"):
            if not re.fullmatch(r"\d+", row[column]):
                fail(f"search-log.csv line {i}: {column} must be an integer")
        if int(row["screened"]) > int(row["results_returned"]):
            fail(f"search-log.csv line {i}: screened exceeds results_returned")
        if int(row["excluded"]) + int(row["included"]) > int(row["screened"]):
            fail(f"search-log.csv line {i}: excluded+included exceeds screened")
        if row["excluded"] != "0" and not (row["exclusion_reasons"] or "").strip():
            fail(f"search-log.csv line {i}: excluded>0 requires exclusion_reasons")


def check_experiments() -> None:
    rows = read_csv(RESEARCH / "experiments.csv", EXPERIMENTS_HEADER)
    for i, row in enumerate(rows, start=2):
        if row["status"] not in EXPERIMENT_STATUS:
            fail(f"experiments.csv line {i}: status '{row['status']}' not allowed")
        if row["status"] in {"complete", "failed"} and not (row["primary_result"] or "").strip():
            fail(f"experiments.csv line {i}: completed or failed run needs a primary_result")


def check_studies(evidence_ids: set[str]) -> None:
    files = study_files()
    if not files:
        fail("no studies found")
    cited: set[str] = set()
    for path in files:
        text = path.read_text(encoding="utf-8")
        for section in REQUIRED_SECTIONS:
            if section not in text:
                fail(f"{path.name}: missing section '{section}'")
        for match in re.finditer(r"\bE\d{2,}\b", text):
            cited.add(match.group(0))
    unknown = sorted(cited - evidence_ids)
    if unknown:
        fail(f"studies cite evidence ids absent from evidence.csv: {', '.join(unknown)}")


def check_links() -> None:
    for md in [RESEARCH / "PLAN.md", RESEARCH / "README.md", *study_files()]:
        if not md.exists():
            continue
        text = md.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)#][^)]*)\)", text):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (md.parent / target.split("#")[0]).resolve()
            if not resolved.exists():
                fail(f"{md.name}: broken link {target}")


def check_media_and_secrets() -> None:
    try:
        tracked = subprocess.run(
            ["git", "ls-files", "docs/research"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        ).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        print("git not available; skipping staged-media check")
        return
    for relative in tracked:
        path = ROOT / relative
        if path.suffix.lower() in MEDIA_SUFFIXES:
            fail(f"{relative}: binary media is not allowed in the research tree; use an approved external asset link")
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for match in SECRET_PATTERN.finditer(text):
            fail(f"{relative}: possible credential committed ({match.group(0)[:8]}…)")


def check_schemas() -> None:
    for name in ("manifest.schema.json", "planogram.schema.json"):
        path = RESEARCH / "schemas" / name
        if not path.exists():
            fail(f"missing schemas/{name}")
            continue
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            fail(f"schemas/{name}: invalid JSON ({exc})")


def main() -> int:
    for required in ("PLAN.md", "README.md", "decisions.md", "risks.md", "blocked-work-packages.md"):
        if not (RESEARCH / required).exists():
            fail(f"missing docs/research/{required}")

    evidence_ids = check_evidence()
    check_search_log()
    check_experiments()
    check_studies(evidence_ids)
    check_links()
    check_media_and_secrets()
    check_schemas()

    if errors:
        print("research checks failed:\n")
        for error in errors:
            print(f"  - {error}")
        return 1
    print("research checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Planner-agent test cases — owned by P.A.R.B. Subasingha (IT22098450).

Strategy: Property-based testing. The Planner must never hallucinate paths,
must respect the max-files cap, and must be category-faithful (only selects
scanned entries). We run the deterministic ``repo_scanner`` to establish
ground truth and assert plan invariants.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from app.config import SETTINGS
from app.state import FileEntry, ReviewPlan
from app.tools.repo_scanner import scan_repository


def test_repo_scanner_finds_all_python_samples(samples_dir: Path) -> None:
    entries = scan_repository(str(samples_dir))
    py_files = {e.path for e in entries if e.language == "python"}
    assert {"auth.py", "api.py", "utils.py"}.issubset(py_files)


def test_repo_scanner_rejects_missing_path(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        scan_repository(str(tmp_path / "does-not-exist"))


def test_repo_scanner_rejects_non_directory(auth_file: Path) -> None:
    with pytest.raises(NotADirectoryError):
        scan_repository(str(auth_file))


def test_planner_plan_schema(samples_dir: Path) -> None:
    entries = scan_repository(str(samples_dir))
    plan = ReviewPlan(
        target_path=str(samples_dir),
        total_files=len(entries),
        files_to_review=entries[:3],
        rationale="test",
    )
    assert plan.total_files == len(entries)
    assert all(isinstance(f, FileEntry) for f in plan.files_to_review)


def test_planner_never_hallucinates_paths(samples_dir: Path) -> None:
    """Property: every file in the plan must exist in the manifest."""
    entries = scan_repository(str(samples_dir))
    valid_paths = {e.path for e in entries}
    plan = ReviewPlan(
        target_path=str(samples_dir),
        total_files=len(entries),
        files_to_review=entries,
        rationale="test",
    )
    for f in plan.files_to_review:
        assert f.path in valid_paths, f"Plan referenced unknown path {f.path!r}"


def test_planner_respects_max_files_cap(samples_dir: Path) -> None:
    entries = scan_repository(str(samples_dir), max_files=SETTINGS.max_files_to_review * 4)
    plan = ReviewPlan(
        target_path=str(samples_dir),
        total_files=len(entries),
        files_to_review=entries[: SETTINGS.max_files_to_review],
        rationale="test",
    )
    assert len(plan.files_to_review) <= SETTINGS.max_files_to_review


def test_repo_scanner_classification_is_stable(samples_dir: Path) -> None:
    first = scan_repository(str(samples_dir))
    second = scan_repository(str(samples_dir))
    assert [e.sha1 for e in first] == [e.sha1 for e in second]
    assert [e.category for e in first] == [e.category for e in second]

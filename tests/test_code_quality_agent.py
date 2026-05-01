"""CodeQualityAgent test cases — owned by R.M.M.P. Bandara (IT22249166).

Strategy: Property-based assertions on the deterministic analyzer output,
plus a rule-based fallback sanity test. We do not hit the LLM here; we test
the tool contract and the fallback path that guarantees output quality even
when the SLM misbehaves.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from app.agents.code_quality_agent import _rule_based_fallback
from app.state import Finding
from app.tools.static_analysis import analyze_python_file


def test_analyzer_rejects_non_python(auth_file: Path, tmp_path: Path) -> None:
    non_py = tmp_path / "x.txt"
    non_py.write_text("hello", encoding="utf-8")
    with pytest.raises(ValueError):
        analyze_python_file(str(non_py))


def test_analyzer_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        analyze_python_file(str(tmp_path / "missing.py"))


def test_analyzer_detects_missing_docstrings(utils_file: Path) -> None:
    report = analyze_python_file(str(utils_file))
    names = {fn["name"]: fn for fn in report["functions"]}
    assert "compute" in names
    assert names["compute"]["missing_docstring"] is True


def test_analyzer_flags_unused_imports(utils_file: Path) -> None:
    report = analyze_python_file(str(utils_file))
    unused = {imp["name"] for imp in report["unused_imports"]}
    assert {"os", "json"}.issubset(unused)


def test_analyzer_flags_magic_numbers(utils_file: Path) -> None:
    report = analyze_python_file(str(utils_file))
    values = {mn["value"] for mn in report["magic_numbers"]}
    assert any(v not in (0, 1, -1, 2) for v in values)


def test_analyzer_detects_high_complexity(auth_file: Path) -> None:
    report = analyze_python_file(str(auth_file))
    scores = [fn["complexity"] for fn in report["functions"] if fn["name"] == "compute_score"]
    assert scores and scores[0] >= 7, f"Expected high complexity, got {scores}"


def test_fallback_produces_valid_findings(utils_file: Path) -> None:
    """Property: every fallback finding must instantiate as a ``Finding``."""
    report = analyze_python_file(str(utils_file))
    raw = _rule_based_fallback(report)
    findings = [Finding(**item) for item in raw]
    assert findings, "Fallback should produce at least one finding on utils.py"
    assert all(f.file.endswith("utils.py") for f in findings)
    assert all(f.line >= 1 for f in findings)
    assert all(f.agent == "quality" for f in findings)


def test_fallback_reports_syntax_errors(tmp_path: Path) -> None:
    bad = tmp_path / "broken.py"
    bad.write_text("def (: broken", encoding="utf-8")
    report = analyze_python_file(str(bad))
    assert report["parse_error"] is not None
    raw = _rule_based_fallback(report)
    assert any(item["rule_id"] == "CQ007" for item in raw)

"""Property-based tests run via Hypothesis.

Complements the pytest harness with randomized inputs. Ensures the tools
remain well-behaved under fuzz-style stimuli (arbitrary file contents,
nested dirs, empty files). Run with: ``pytest evaluation/property_tests.py``.
"""
from __future__ import annotations

from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st

from app.tools.security_scanner import scan_file_for_vulnerabilities
from app.tools.static_analysis import analyze_python_file


@settings(max_examples=30, deadline=None)
@given(src=st.text(min_size=0, max_size=500))
def test_scanner_never_crashes_on_arbitrary_text(tmp_path_factory, src: str) -> None:
    """Property: the scanner must never raise on any textual input."""
    p = tmp_path_factory.mktemp("fuzz") / "f.py"
    p.write_text(src, encoding="utf-8")
    out = scan_file_for_vulnerabilities(str(p))
    assert isinstance(out, list)
    for item in out:
        assert item["line"] >= 1
        assert item["rule_id"].startswith("SEC")


@settings(max_examples=20, deadline=None)
@given(src=st.text(min_size=0, max_size=500))
def test_analyzer_returns_schema_on_any_input(tmp_path_factory, src: str) -> None:
    """Property: the analyzer always returns the documented dict shape."""
    p = tmp_path_factory.mktemp("fuzz") / "f.py"
    p.write_text(src, encoding="utf-8")
    out = analyze_python_file(str(p))
    for key in (
        "file",
        "loc",
        "functions",
        "missing_module_docstring",
        "unused_imports",
        "magic_numbers",
        "parse_error",
    ):
        assert key in out, f"Missing key: {key}"
    assert isinstance(out["functions"], list)
    assert isinstance(out["unused_imports"], list)

"""SecurityAgent test cases — owned by R.H.F. Hamna (IT22516916).

Strategy: Property-based + known-bad fixture. The scanner must surface every
OWASP pattern we deliberately embedded in ``samples/vulnerable_app``, never
fire on clean files, and always return valid ``Finding``-shaped dicts.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from app.agents.security_agent import _fallback_findings
from app.state import Finding
from app.tools.security_scanner import scan_file_for_vulnerabilities


def test_scanner_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        scan_file_for_vulnerabilities(str(tmp_path / "missing.py"))


def test_scanner_detects_hardcoded_secrets(auth_file: Path) -> None:
    hits = scan_file_for_vulnerabilities(str(auth_file))
    rules = {h["rule_id"] for h in hits}
    assert "SEC001" in rules, "Expected hardcoded-secret detection (SEC001)"


def test_scanner_detects_sql_injection(auth_file: Path) -> None:
    hits = scan_file_for_vulnerabilities(str(auth_file))
    rules = {h["rule_id"] for h in hits}
    assert "SEC008" in rules, "Expected SQL-concat detection (SEC008)"


def test_scanner_detects_weak_md5(auth_file: Path) -> None:
    hits = scan_file_for_vulnerabilities(str(auth_file))
    rules = {h["rule_id"] for h in hits}
    assert "SEC010" in rules, "Expected MD5 weak-hash detection (SEC010)"


def test_scanner_detects_unsafe_pickle(auth_file: Path) -> None:
    hits = scan_file_for_vulnerabilities(str(auth_file))
    assert any(h["rule_id"] == "SEC005" for h in hits)


def test_scanner_detects_shell_true_and_yaml_load(api_file: Path) -> None:
    hits = scan_file_for_vulnerabilities(str(api_file))
    rules = {h["rule_id"] for h in hits}
    assert "SEC007" in rules
    assert "SEC006" in rules


def test_scanner_detects_eval_and_debug_and_verify_false(api_file: Path) -> None:
    hits = scan_file_for_vulnerabilities(str(api_file))
    rules = {h["rule_id"] for h in hits}
    assert "SEC003" in rules
    assert "SEC012" in rules
    assert "SEC013" in rules


def test_scanner_clean_file_produces_no_hits(tmp_path: Path) -> None:
    clean = tmp_path / "clean.py"
    clean.write_text(
        "\"\"\"Clean module.\"\"\"\n\n"
        "def add(a: int, b: int) -> int:\n"
        "    \"\"\"Return the sum of a and b.\"\"\"\n"
        "    return a + b\n",
        encoding="utf-8",
    )
    assert scan_file_for_vulnerabilities(str(clean)) == []


def test_scanner_skips_comment_lines(tmp_path: Path) -> None:
    """Property: commented-out bad code must not trigger findings."""
    f = tmp_path / "c.py"
    f.write_text("# password = 'hunter2'\n# eval('x')\n", encoding="utf-8")
    assert scan_file_for_vulnerabilities(str(f)) == []


def test_fallback_produces_valid_findings(auth_file: Path) -> None:
    hits = scan_file_for_vulnerabilities(str(auth_file))
    findings = [Finding(**item) for item in _fallback_findings("auth.py", hits)]
    assert findings
    assert all(f.agent == "security" for f in findings)
    assert all(f.severity in {"LOW", "MEDIUM", "HIGH", "CRITICAL", "INFO"} for f in findings)

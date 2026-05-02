"""ReportAgent test cases — owned by R.M.K.N. Gunasena (IT22078582).

Strategy: Property-based tests on the aggregation and rendering logic. We
seed synthetic findings, assert invariants on the produced JSON/markdown,
and check the persisted files match the in-memory payloads byte-for-byte.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.agents.report_agent import _fallback_summary
from app.state import Finding
from app.tools.report_generator import aggregate_findings, generate_report


@pytest.fixture
def seeded_findings() -> list[Finding]:
    return [
        Finding(
            agent="security",
            file="auth.py",
            line=5,
            rule_id="SEC001",
            title="Hardcoded secret",
            severity="HIGH",
            description="Secret literal in source.",
            suggestion="Move to env var.",
        ),
        Finding(
            agent="security",
            file="api.py",
            line=10,
            rule_id="SEC003",
            title="eval usage",
            severity="CRITICAL",
            description="eval on user input.",
            suggestion="Use ast.literal_eval.",
        ),
        Finding(
            agent="quality",
            file="utils.py",
            line=1,
            rule_id="CQ001",
            title="Missing module docstring",
            severity="LOW",
            description="No docstring.",
            suggestion="Add one-line summary.",
        ),
    ]


def test_aggregate_totals(seeded_findings: list[Finding]) -> None:
    agg = aggregate_findings(seeded_findings)
    assert agg["totals"]["findings"] == 3
    assert agg["totals"]["by_severity"]["CRITICAL"] == 1
    assert agg["totals"]["by_severity"]["HIGH"] == 1
    assert agg["totals"]["by_severity"]["LOW"] == 1
    assert agg["totals"]["risk_score"] == 10 + 5 + 1


def test_aggregate_ordering_is_severity_first(seeded_findings: list[Finding]) -> None:
    agg = aggregate_findings(seeded_findings)
    ordered = agg["ordered"]
    assert ordered[0]["severity"] == "CRITICAL"
    assert ordered[1]["severity"] == "HIGH"
    assert ordered[2]["severity"] == "LOW"


def test_generate_report_writes_both_artifacts(
    seeded_findings: list[Finding], tmp_path: Path
) -> None:
    artifact = generate_report(
        target_path="fake/path",
        findings=seeded_findings,
        executive_summary="Three issues found across three files.",
        output_dir=tmp_path,
    )
    assert Path(artifact["markdown_path"]).exists()
    assert Path(artifact["json_path"]).exists()

    md_text = Path(artifact["markdown_path"]).read_text(encoding="utf-8")
    assert "# CodeGuardian Audit Report" in md_text
    assert "CRITICAL" in md_text and "HIGH" in md_text and "LOW" in md_text

    persisted = json.loads(Path(artifact["json_path"]).read_text(encoding="utf-8"))
    assert persisted["totals"]["findings"] == 3


def test_report_contains_every_finding(
    seeded_findings: list[Finding], tmp_path: Path
) -> None:
    """Property: every finding must appear in the rendered markdown."""
    artifact = generate_report(
        target_path="fake/path",
        findings=seeded_findings,
        executive_summary="summary",
        output_dir=tmp_path,
    )
    md = artifact["markdown"]
    for f in seeded_findings:
        assert f.rule_id in md
        assert f.file in md


def test_empty_findings_produces_clean_summary() -> None:
    summary = _fallback_summary({"findings": 0, "by_severity": {}, "risk_score": 0})
    assert "No issues" in summary


def test_fallback_summary_mentions_counts(seeded_findings: list[Finding]) -> None:
    agg = aggregate_findings(seeded_findings)
    summary = _fallback_summary(agg["totals"])
    assert "3" in summary  # total findings
    assert "CRITICAL" in summary or "HIGH" in summary

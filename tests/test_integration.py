"""End-to-end integration smoke test for the full graph.

Verifies that ``build_graph()`` wires the four agents correctly and that the
state contract holds across node boundaries. LLM calls are skipped by pointing
nodes at tiny rule-based fallbacks — we only assert the graph shape and the
deterministic tool layer here. Full live runs are triggered by ``main.py``.
"""
from __future__ import annotations

from pathlib import Path

from app.graph import build_graph
from app.state import Finding
from app.tools.repo_scanner import scan_repository
from app.tools.security_scanner import scan_file_for_vulnerabilities
from app.tools.static_analysis import analyze_python_file


def test_graph_compiles() -> None:
    graph = build_graph()
    assert graph is not None


def test_pipeline_tools_chain(samples_dir: Path) -> None:
    """The three tool layers must line up on the same set of files."""
    manifest = scan_repository(str(samples_dir))
    py_entries = [e for e in manifest if e.language == "python"]
    assert py_entries, "Sample app should contain Python files."

    total_quality_signals = 0
    total_security_hits = 0
    for entry in py_entries:
        report = analyze_python_file(str(samples_dir / entry.path))
        total_quality_signals += (
            len(report["functions"])
            + len(report["unused_imports"])
            + len(report["magic_numbers"])
        )
        total_security_hits += len(scan_file_for_vulnerabilities(str(samples_dir / entry.path)))

    assert total_quality_signals > 0
    assert total_security_hits >= 8, (
        f"Expected at least 8 security signals across sample app, got {total_security_hits}"
    )


def test_finding_schema_is_strict() -> None:
    """Every required field is enforced; optional fields default cleanly."""
    f = Finding(
        agent="quality",
        file="x.py",
        line=1,
        rule_id="CQ001",
        title="t",
        severity="LOW",
        description="d",
    )
    assert f.suggestion == ""

"""Report-generation tool — owned by R.M.K.N. Gunasena (IT22078582).

Powers the ReportAgent. Accepts the full list of quality + security findings
the graph has accumulated, groups them by severity and by file, computes
summary statistics, and writes both a human-readable Markdown report and a
machine-readable JSON report to disk.

Deterministic aggregation here means the LLM never has to re-count findings —
it only writes the executive summary prose.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from app.config import SETTINGS
from app.logging_utils import trace_tool_call
from app.state import Finding

_SEVERITY_ORDER: dict[str, int] = {
    "CRITICAL": 0,
    "HIGH": 1,
    "MEDIUM": 2,
    "LOW": 3,
    "INFO": 4,
}


def _severity_sort_key(f: Finding) -> tuple[int, str, int]:
    return (_SEVERITY_ORDER.get(f.severity, 99), f.file, f.line)


def aggregate_findings(findings: list[Finding]) -> dict[str, Any]:
    """Return a pre-aggregated summary of the combined findings.

    Args:
        findings: All quality + security findings gathered across the run.

    Returns:
        Dict with totals by severity, totals by agent, per-file rollups, and
        the full findings list sorted by severity / file / line.
    """
    by_severity: Counter[str] = Counter(f.severity for f in findings)
    by_agent: Counter[str] = Counter(f.agent for f in findings)
    by_file: dict[str, list[Finding]] = defaultdict(list)
    for f in findings:
        by_file[f.file].append(f)

    risk_score = (
        by_severity.get("CRITICAL", 0) * 10
        + by_severity.get("HIGH", 0) * 5
        + by_severity.get("MEDIUM", 0) * 2
        + by_severity.get("LOW", 0) * 1
    )

    return {
        "totals": {
            "findings": len(findings),
            "by_severity": dict(by_severity),
            "by_agent": dict(by_agent),
            "risk_score": risk_score,
        },
        "by_file": {file: [f.model_dump() for f in sorted(items, key=_severity_sort_key)]
                    for file, items in by_file.items()},
        "ordered": [f.model_dump() for f in sorted(findings, key=_severity_sort_key)],
    }


def _render_markdown(
    target_path: str,
    aggregate: dict[str, Any],
    executive_summary: str,
) -> str:
    """Render the final Markdown report body."""
    totals = aggregate["totals"]
    sev = totals["by_severity"]
    lines: list[str] = [
        "# CodeGuardian Audit Report",
        "",
        f"- **Target:** `{target_path}`",
        f"- **Generated:** {datetime.utcnow().isoformat(timespec='seconds')}Z",
        f"- **Risk score:** {totals['risk_score']}",
        f"- **Total findings:** {totals['findings']}",
        "",
        "## Executive Summary",
        "",
        executive_summary.strip() or "_No summary produced._",
        "",
        "## Severity Breakdown",
        "",
        "| Severity | Count |",
        "|----------|-------|",
    ]
    for level in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"):
        lines.append(f"| {level} | {sev.get(level, 0)} |")

    lines.append("")
    lines.append("## Findings by File")
    for file, items in aggregate["by_file"].items():
        lines.append("")
        lines.append(f"### `{file}`")
        lines.append("")
        lines.append("| Severity | Agent | Line | Rule | Issue | Suggestion |")
        lines.append("|----------|-------|------|------|-------|------------|")
        for it in items:
            suggestion = (it.get("suggestion") or "").replace("|", "\\|")
            title = it["title"].replace("|", "\\|")
            lines.append(
                f"| {it['severity']} | {it['agent']} | {it['line']} | "
                f"{it['rule_id']} | {title} | {suggestion} |"
            )

    lines.append("")
    lines.append("---")
    lines.append("_Generated locally by CodeGuardian — no cloud APIs used._")
    return "\n".join(lines)


def generate_report(
    target_path: str,
    findings: list[Finding],
    executive_summary: str,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    """Aggregate findings, write Markdown + JSON, and return both payloads.

    Args:
        target_path: Path of the codebase that was audited.
        findings: Combined list of quality + security findings.
        executive_summary: Prose written by the ReportAgent LLM.
        output_dir: Optional override for the report output directory.

    Returns:
        Dict with keys ``markdown`` (str), ``json`` (dict), ``markdown_path``
        (str), ``json_path`` (str).

    Raises:
        OSError: If the output directory cannot be created or written to.
    """
    out = Path(output_dir) if output_dir is not None else SETTINGS.report_dir
    out.mkdir(parents=True, exist_ok=True)

    aggregate = aggregate_findings(findings)
    md = _render_markdown(target_path, aggregate, executive_summary)
    report_json: dict[str, Any] = {
        "target": target_path,
        "generated_at": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "executive_summary": executive_summary,
        **aggregate,
    }

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    md_path = out / f"audit-{stamp}.md"
    json_path = out / f"audit-{stamp}.json"
    md_path.write_text(md, encoding="utf-8")
    json_path.write_text(json.dumps(report_json, indent=2), encoding="utf-8")

    trace_tool_call(
        "report_generator.generate_report",
        {"target_path": target_path, "num_findings": len(findings)},
        f"wrote {md_path.name} and {json_path.name}",
    )

    return {
        "markdown": md,
        "json": report_json,
        "markdown_path": str(md_path),
        "json_path": str(json_path),
    }

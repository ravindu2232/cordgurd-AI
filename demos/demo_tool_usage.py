"""Demo 1 — Example Tool Usage.

Screenshot this output for the 'Example Tool Usage' section of the report.
Invokes each of the 4 custom tools directly (no LLM) and pretty-prints results.

Run from the project root (PowerShell or bash):
    python demos/demo_tool_usage.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule

from app.state import Finding
from app.tools.repo_scanner import scan_repository
from app.tools.static_analysis import analyze_python_file
from app.tools.security_scanner import scan_file_for_vulnerabilities
from app.tools.report_generator import aggregate_findings, generate_report

CONSOLE = Console(force_terminal=True, legacy_windows=False, emoji=False)
TARGET = Path("samples/vulnerable_app").resolve()


def _to_jsonable(obj):
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    if isinstance(obj, list):
        return [_to_jsonable(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _to_jsonable(v) for k, v in obj.items()}
    return obj


def _dump(title: str, data, limit: int = 6) -> None:
    CONSOLE.print(Rule(f"[bold cyan]{title}[/]"))
    payload = _to_jsonable(data)
    if isinstance(payload, list) and len(payload) > limit:
        CONSOLE.print(json.dumps(payload[:limit], indent=2, default=str))
        CONSOLE.print(f"... ({len(payload) - limit} more items omitted)")
    else:
        CONSOLE.print(json.dumps(payload, indent=2, default=str))


def main() -> None:
    CONSOLE.print(Panel.fit("[bold]DEMO 1 - Example Tool Usage[/]", border_style="cyan"))

    # Tool 1 : Repo Scanner (Subasingha IT22098450)
    files = scan_repository(str(TARGET))
    _dump("Tool 1 : scan_repository(target)  ->  list[FileEntry]", files)

    # Tool 2 : Static Analysis (Bandara IT22249166)
    sample = next((f for f in files if f.path.endswith("auth.py")), files[0])
    sample_full = str(TARGET / sample.path)
    quality_raw = analyze_python_file(sample_full)
    _dump("Tool 2 : analyze_python_file(auth.py)  ->  dict", quality_raw)

    # Tool 3 : Security Scanner (Hamna IT22516916)
    security_raw = scan_file_for_vulnerabilities(sample_full)
    _dump("Tool 3 : scan_file_for_vulnerabilities(auth.py)  ->  list[dict]", security_raw)

    # Tool 4 : Report Generator (Gunasena IT22078582)
    # Promote raw rows into Finding objects (the agents normally do this).
    findings: list[Finding] = []
    for issue in quality_raw.get("unused_imports", []):
        findings.append(Finding(
            agent="quality", file=sample_full, line=issue["line"],
            rule_id="CQ001", title=f"Unused import: {issue['name']}",
            severity="LOW", description="Detected by AST visitor.",
            suggestion="Remove the import.",
        ))
    for fn in quality_raw.get("functions", []):
        if fn.get("complexity", 0) > 10:
            findings.append(Finding(
                agent="quality", file=sample_full, line=fn["line"],
                rule_id="CQ004", title=f"High cyclomatic complexity in {fn['name']}",
                severity="MEDIUM", description=f"complexity={fn['complexity']}",
                suggestion="Refactor into smaller helpers.",
            ))
    for s in security_raw:
        findings.append(Finding(
            agent="security", file=sample_full, line=s["line"],
            rule_id=s["rule_id"], title=s["title"],
            severity=s["severity"], description=s.get("snippet", ""),
            suggestion=f"OWASP: {s.get('owasp', '')}",
        ))

    summary = aggregate_findings(findings)
    _dump("Tool 4a : aggregate_findings(...)  ->  totals", summary["totals"])

    output = generate_report(
        target_path=str(TARGET),
        findings=findings,
        executive_summary="Demo run - deterministic aggregation only (no LLM).",
    )
    _dump("Tool 4b : generate_report(...)  ->  output paths", {
        "markdown_path": output["markdown_path"],
        "json_path": output["json_path"],
    })

    CONSOLE.print(Rule("[bold green]DEMO 1 COMPLETE[/]"))


if __name__ == "__main__":
    main()

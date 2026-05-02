"""CLI entry point — runs the full CodeGuardian swarm against a target path.

Usage:
    python main.py <path-to-codebase>
    python main.py samples/vulnerable_app   # runs the bundled demo

The run prints a Rich console trace, writes a JSONL trace file to ``logs/``,
and saves the audit report to ``reports/``.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from app.config import SETTINGS
from app.graph import build_graph
from app.logging_utils import TRACE_FILE, get_logger
from app.state import GraphState

_LOG = get_logger("main")
_CONSOLE = Console(force_terminal=True, legacy_windows=False, emoji=False)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CodeGuardian Multi-Agent Code Audit")
    parser.add_argument(
        "target",
        nargs="?",
        default="samples/vulnerable_app",
        help="Path to the codebase to audit (default: samples/vulnerable_app).",
    )
    return parser.parse_args()


def _print_banner(target: Path) -> None:
    _CONSOLE.print(
        Panel.fit(
            f"[bold]CodeGuardian[/] — local multi-agent code audit\n"
            f"target: [cyan]{target}[/]\n"
            f"models: planner=[magenta]{SETTINGS.planner_model}[/] "
            f"quality=[magenta]{SETTINGS.quality_model}[/] "
            f"security=[magenta]{SETTINGS.security_model}[/] "
            f"report=[magenta]{SETTINGS.report_model}[/]",
            border_style="cyan",
        )
    )


def _print_summary(state: dict) -> None:
    findings = list(state.get("quality_findings", [])) + list(state.get("security_findings", []))
    sev: dict[str, int] = {}
    for f in findings:
        sev[f.severity] = sev.get(f.severity, 0) + 1

    table = Table(title="Final Audit Summary", show_edge=True)
    table.add_column("Severity", style="bold")
    table.add_column("Count", justify="right")
    for level in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"):
        table.add_row(level, str(sev.get(level, 0)))
    _CONSOLE.print(table)

    trace_table = Table(title="Agent Trace", show_edge=True)
    trace_table.add_column("Agent")
    trace_table.add_column("Model")
    trace_table.add_column("Tools", justify="right")
    trace_table.add_column("Duration (ms)", justify="right")
    trace_table.add_column("OK")
    for t in state.get("traces", []):
        trace_table.add_row(
            t.agent,
            t.model,
            str(len(t.tool_calls)),
            str(t.duration_ms),
            "OK" if t.ok else "FAIL",
        )
    _CONSOLE.print(trace_table)

    _CONSOLE.print(f"\n[green]Trace written to:[/] {TRACE_FILE}")
    _CONSOLE.print(
        f"[green]Reports written to:[/] {SETTINGS.report_dir.resolve()}\n"
    )


def run(target_path: str) -> dict:
    """Run the swarm against ``target_path`` and return the final state."""
    target = Path(target_path).resolve()
    if not target.exists():
        _LOG.error(f"Target path does not exist: {target}")
        sys.exit(2)

    _print_banner(target)
    graph = build_graph()
    initial: GraphState = {"target_path": str(target)}
    final_state = graph.invoke(initial, config={"recursion_limit": 25})
    _print_summary(final_state)
    return final_state


def main() -> None:
    args = _parse_args()
    run(args.target)


if __name__ == "__main__":
    main()

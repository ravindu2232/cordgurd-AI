"""Demo 3 — LLMOps / AgentOps Observability.

Screenshot this output for the 'LLMOps / AgentOps Observability' section.
Shows:
  1. A live agent span (console log with start / OK / duration).
  2. A live tool-call trace line.
  3. The resulting JSONL records appended to logs/trace-*.jsonl.
  4. A summary table: counts of agent.start / agent.end / tool.call per agent.

Run from the project root:
    python demos/demo_observability.py
"""
from __future__ import annotations

import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from rich.syntax import Syntax
from rich.table import Table

from app.logging_utils import TRACE_FILE, agent_span, trace_tool_call

CONSOLE = Console(force_terminal=True, legacy_windows=False, emoji=False)


def _simulate_agent_run() -> None:
    """Produce exactly the same trace records the real pipeline emits."""
    with agent_span("planner", "qwen2.5:14b", "target=samples/vulnerable_app") as span:
        trace_tool_call(
            "repo_scanner.scan_repository",
            {"target": "samples/vulnerable_app"},
            "scanned 3 python files",
        )
        span["tool_calls"].append("repo_scanner.scan_repository")
        span["output_summary"] = "planned 3 files"
        time.sleep(0.05)

    with agent_span("code_quality", "qwen2.5-coder:7b", "review auth.py") as span:
        trace_tool_call(
            "static_analysis.analyze_python_file",
            {"path": "samples/vulnerable_app/auth.py"},
            "found 4 quality findings",
        )
        span["tool_calls"].append("static_analysis.analyze_python_file")
        span["output_summary"] = "4 findings"
        time.sleep(0.05)

    with agent_span("security", "qwen2.5-coder:7b", "review auth.py") as span:
        trace_tool_call(
            "security_scanner.scan_for_vulnerabilities",
            {"path": "samples/vulnerable_app/auth.py"},
            "found 5 security findings (CRITICAL=2 HIGH=2 MEDIUM=1)",
        )
        span["tool_calls"].append("security_scanner.scan_for_vulnerabilities")
        span["output_summary"] = "5 findings"
        time.sleep(0.05)


def _tail_trace_file(n: int = 8) -> list[dict]:
    """Read the last ``n`` records from the active trace file."""
    if not TRACE_FILE.exists():
        return []
    lines = TRACE_FILE.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines[-n:] if line.strip()]


def _summarise(records: list[dict]) -> Table:
    by_event: Counter[str] = Counter(r["event"] for r in records)
    by_agent: Counter[str] = Counter(r.get("agent", "-") for r in records if "agent" in r)

    table = Table(title="Trace summary", show_edge=True, header_style="bold cyan")
    table.add_column("Dimension")
    table.add_column("Count")
    for k, v in by_event.items():
        table.add_row(f"event={k}", str(v))
    for k, v in by_agent.items():
        table.add_row(f"agent={k}", str(v))
    return table


def _pretty_jsonl(records: list[dict]) -> Syntax:
    text = "\n".join(json.dumps(r, default=str) for r in records)
    return Syntax(text, "json", theme="ansi_dark", line_numbers=True, word_wrap=True)


def main() -> None:
    CONSOLE.print(Panel.fit("[bold]DEMO 3 - LLMOps / AgentOps Observability[/]", border_style="cyan"))
    CONSOLE.print(f"Active trace file: [green]{TRACE_FILE}[/]\n")

    CONSOLE.print(Rule("[bold]1. Live agent spans + tool calls (console output)[/]"))
    _simulate_agent_run()

    CONSOLE.print(Rule("[bold]2. JSONL records written to disk (tail)[/]"))
    records = _tail_trace_file(n=12)
    if records:
        CONSOLE.print(_pretty_jsonl(records))
    else:
        CONSOLE.print("[yellow]Trace file empty — run main.py first.[/]")

    CONSOLE.print(Rule("[bold]3. Aggregate trace summary[/]"))
    CONSOLE.print(_summarise(records))

    # Also list every trace file that has been recorded in ./logs
    CONSOLE.print(Rule("[bold]4. All trace files in logs/[/]"))
    for p in sorted(Path("logs").glob("trace-*.jsonl")):
        CONSOLE.print(f"  {p.name}   ({p.stat().st_size} bytes)")

    CONSOLE.print(Rule("[bold green]DEMO 3 COMPLETE[/]"))


if __name__ == "__main__":
    main()

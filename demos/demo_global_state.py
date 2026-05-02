"""Demo 2 — Global State Structure.

Screenshot this output for the 'Global State Structure' section of the report.
Shows:
  1. The GraphState TypedDict schema (keys + annotated reducers).
  2. The Pydantic models that populate each slot.
  3. A simulated populated state snapshot after a partial run.

Run from the project root:
    python demos/demo_global_state.py
"""
from __future__ import annotations

import json
import sys
import typing
from pathlib import Path
from typing import get_type_hints

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table

from app.state import (
    AgentTrace,
    FileEntry,
    Finding,
    GraphState,
    ReviewPlan,
)

CONSOLE = Console(force_terminal=True, legacy_windows=False, emoji=False)


def _schema_table(title: str, model_cls) -> Table:
    table = Table(title=title, show_edge=True, header_style="bold cyan")
    table.add_column("Field")
    table.add_column("Type")
    table.add_column("Default / Notes")
    for name, field in model_cls.model_fields.items():
        type_str = str(field.annotation).replace("typing.", "")
        default = "required" if field.is_required() else repr(field.default)
        table.add_row(name, type_str, default)
    return table


def _graphstate_table() -> Table:
    table = Table(title="GraphState (LangGraph TypedDict)", show_edge=True, header_style="bold cyan")
    table.add_column("Key")
    table.add_column("Type / Reducer")
    hints = get_type_hints(GraphState, include_extras=True)
    for key, hint in hints.items():
        args = typing.get_args(hint)
        if args and len(args) >= 2 and "Annotated" in str(hint):
            base = str(args[0]).replace("typing.", "")
            reducer = getattr(args[1], "__name__", str(args[1]))
            table.add_row(key, f"{base}  (reducer={reducer})")
        else:
            table.add_row(key, str(hint).replace("typing.", ""))
    return table


def main() -> None:
    CONSOLE.print(Panel.fit("[bold]DEMO 2 - Global State Structure[/]", border_style="cyan"))

    CONSOLE.print(Rule("[bold]1. GraphState TypedDict keys + reducers[/]"))
    CONSOLE.print(_graphstate_table())

    CONSOLE.print(Rule("[bold]2. Pydantic sub-schemas[/]"))
    CONSOLE.print(_schema_table("FileEntry", FileEntry))
    CONSOLE.print(_schema_table("ReviewPlan", ReviewPlan))
    CONSOLE.print(_schema_table("Finding", Finding))
    CONSOLE.print(_schema_table("AgentTrace", AgentTrace))

    CONSOLE.print(Rule("[bold]3. Example populated state (truncated)[/]"))
    example_file = FileEntry(
        path="samples/vulnerable_app/auth.py",
        language="python",
        loc=55,
        sha1="abcd1234ef567890",
        category="source",
    )
    example_state = {
        "target_path": "samples/vulnerable_app",
        "plan": ReviewPlan(
            target_path="samples/vulnerable_app",
            total_files=3,
            files_to_review=[example_file],
            rationale="Prioritised auth.py for SQL/crypto risks first.",
        ).model_dump(),
        "quality_findings": [
            Finding(
                agent="quality",
                rule_id="CQ004",
                severity="MEDIUM",
                file="samples/vulnerable_app/auth.py",
                line=41,
                title="High cyclomatic complexity",
                description="Function compute_score has complexity 12",
                suggestion="Refactor into smaller helpers",
            ).model_dump(),
        ],
        "security_findings": [
            Finding(
                agent="security",
                rule_id="SEC004",
                severity="CRITICAL",
                file="samples/vulnerable_app/auth.py",
                line=17,
                title="SQL injection via string concatenation",
                description="User input flows into SQL string",
                suggestion="Use parameterised queries",
            ).model_dump(),
        ],
        "traces": [
            AgentTrace(
                agent="planner",
                model="qwen2.5:14b",
                tool_calls=["scan_repository"],
                input_summary="target=samples/vulnerable_app",
                output_summary="3 files planned",
                duration_ms=1830,
                ok=True,
            ).model_dump(),
        ],
        "final_report_md": "reports/audit-20260425-021530.md",
        "final_report_json": {"path": "reports/audit-20260425-021530.json"},
        "errors": [],
    }
    CONSOLE.print(json.dumps(example_state, indent=2, default=str))

    CONSOLE.print(Rule("[bold green]DEMO 2 COMPLETE[/]"))


if __name__ == "__main__":
    main()

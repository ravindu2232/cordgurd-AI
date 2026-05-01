"""CodeQualityAgent — owned by R.M.M.P. Bandara (IT22249166).

Reviews every file listed in the Planner's :class:`ReviewPlan` using the
``static_analysis`` tool, then asks a local SLM to convert the structured
analyzer output into :class:`Finding` records with concise fix suggestions.
"""
from __future__ import annotations

import json
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage

from app.config import SETTINGS
from app.llm import build_llm, extract_json
from app.logging_utils import agent_span, get_logger
from app.state import AgentTrace, Finding, GraphState
from app.tools.static_analysis import analyze_python_file

_LOG = get_logger("code_quality_agent")
_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "quality.md"


def _rule_based_fallback(report: dict) -> list[dict]:
    """Generate findings directly from the analyzer report without the LLM.

    Used when the SLM returns unparseable JSON — guarantees the pipeline still
    produces structured output. Rules mirror the prompt's rule_id contract.
    """
    findings: list[dict] = []
    file = report["file"]
    if report.get("parse_error"):
        findings.append(
            {
                "agent": "quality",
                "file": file,
                "line": 1,
                "rule_id": "CQ007",
                "title": "Syntax / parse error",
                "severity": "CRITICAL",
                "description": report["parse_error"],
                "suggestion": "Fix the syntax error so the module can be imported.",
            }
        )
        return findings
    if report.get("missing_module_docstring"):
        findings.append(
            {
                "agent": "quality",
                "file": file,
                "line": 1,
                "rule_id": "CQ001",
                "title": "Missing module docstring",
                "severity": "LOW",
                "description": "Top-of-module docstring is absent.",
                "suggestion": "Add a short triple-quoted summary at the top of the module.",
            }
        )
    for fn in report.get("functions", []):
        if fn["complexity"] > 15:
            severity = "HIGH"
        elif fn["complexity"] > 10:
            severity = "MEDIUM"
        else:
            severity = None
        if severity:
            findings.append(
                {
                    "agent": "quality",
                    "file": file,
                    "line": fn["line"],
                    "rule_id": "CQ003",
                    "title": f"High cyclomatic complexity in {fn['name']} ({fn['complexity']})",
                    "severity": severity,
                    "description": "Function has too many branches, making it hard to test and maintain.",
                    "suggestion": "Extract helper functions or use early returns to flatten branches.",
                }
            )
        if fn["length"] > 50:
            findings.append(
                {
                    "agent": "quality",
                    "file": file,
                    "line": fn["line"],
                    "rule_id": "CQ004",
                    "title": f"Long function {fn['name']} ({fn['length']} lines)",
                    "severity": "MEDIUM",
                    "description": "Function body exceeds 50 lines.",
                    "suggestion": "Split into cohesive helpers with single responsibilities.",
                }
            )
        if fn["missing_docstring"]:
            findings.append(
                {
                    "agent": "quality",
                    "file": file,
                    "line": fn["line"],
                    "rule_id": "CQ002",
                    "title": f"Missing docstring in {fn['name']}",
                    "severity": "LOW",
                    "description": "Public function has no docstring.",
                    "suggestion": "Add a one-line docstring describing inputs and outputs.",
                }
            )
    for imp in report.get("unused_imports", []):
        findings.append(
            {
                "agent": "quality",
                "file": file,
                "line": imp["line"],
                "rule_id": "CQ005",
                "title": f"Unused import: {imp['name']}",
                "severity": "LOW",
                "description": "Imported name is never referenced.",
                "suggestion": "Remove the unused import.",
            }
        )
    return findings


def code_quality_agent(state: GraphState) -> dict:
    """Produce quality findings for every file in the plan."""
    plan = state["plan"]
    prompt = _PROMPT_PATH.read_text(encoding="utf-8")
    llm = build_llm(SETTINGS.quality_model)

    all_findings: list[Finding] = []
    tool_calls: list[str] = []

    with agent_span(
        "code_quality_agent",
        SETTINGS.quality_model,
        f"{len(plan.files_to_review)} files",
    ) as span:
        for entry in plan.files_to_review:
            if entry.language != "python":
                continue
            abs_path = (Path(plan.target_path) / entry.path).resolve()
            try:
                report = analyze_python_file(str(abs_path))
            except (FileNotFoundError, ValueError) as exc:
                _LOG.warning(f"Skipping {entry.path}: {exc}")
                continue
            tool_calls.append(f"static_analysis.analyze_python_file({entry.path})")

            per_file: list[dict] = []
            try:
                reply = llm.invoke(
                    [
                        SystemMessage(content=prompt),
                        HumanMessage(
                            content=(
                                f"Analyzer report for `{entry.path}`:\n"
                                f"```json\n{json.dumps(report, indent=2)}\n```\n"
                                f"Return the findings JSON array."
                            )
                        ),
                    ]
                )
                raw = reply.content if isinstance(reply.content, str) else str(reply.content)
                data = extract_json(raw)
                if isinstance(data, list):
                    per_file = data
            except Exception as exc:
                _LOG.warning(f"LLM failed on {entry.path} ({exc!r}); using rule fallback.")

            if not per_file:
                per_file = _rule_based_fallback(report)

            for item in per_file:
                item["agent"] = "quality"
                item["file"] = entry.path
                try:
                    all_findings.append(Finding(**item))
                except Exception as exc:
                    _LOG.debug(f"Dropped malformed finding: {item} ({exc})")

        span["tool_calls"] = tool_calls
        span["output_summary"] = f"{len(all_findings)} findings"

    return {
        "quality_findings": all_findings,
        "traces": [
            AgentTrace(
                agent="code_quality_agent",
                model=SETTINGS.quality_model,
                tool_calls=tool_calls,
                input_summary=f"{len(plan.files_to_review)} files",
                output_summary=f"{len(all_findings)} findings",
                duration_ms=span.get("duration_ms", 0),
            )
        ],
    }

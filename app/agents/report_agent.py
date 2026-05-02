"""ReportAgent — owned by R.M.K.N. Gunasena (IT22078582).

Aggregates every finding the graph has accumulated, has the LLM write a
4–8-sentence executive summary grounded in the aggregate totals, then
persists both Markdown and JSON audit reports via the ``report_generator``
tool.
"""
from __future__ import annotations

import json
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage

from app.config import SETTINGS
from app.llm import build_llm
from app.logging_utils import agent_span, get_logger
from app.state import AgentTrace, GraphState
from app.tools.report_generator import aggregate_findings, generate_report

_LOG = get_logger("report_agent")
_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "report.md"


def _fallback_summary(totals: dict) -> str:
    sev = totals["by_severity"]
    if totals["findings"] == 0:
        return "No issues detected across the scanned files. The codebase passes the deterministic checks; no further action is required."
    parts: list[str] = []
    parts.append(
        f"The audit produced {totals['findings']} findings with an aggregate risk score of {totals['risk_score']}."
    )
    severe = sev.get("CRITICAL", 0) + sev.get("HIGH", 0)
    if severe:
        parts.append(
            f"{severe} of these are CRITICAL or HIGH severity and warrant immediate triage."
        )
    dominant = max(sev.items(), key=lambda kv: kv[1]) if sev else None
    if dominant:
        parts.append(f"The most common severity bucket is {dominant[0]} ({dominant[1]}).")
    parts.append(
        "Recommended next step: fix every CRITICAL/HIGH finding before the next release, then sweep the MEDIUM/LOW bucket in the next sprint."
    )
    return " ".join(parts)


def report_agent(state: GraphState) -> dict:
    """Synthesize the final audit report and persist it."""
    findings = list(state.get("quality_findings", [])) + list(state.get("security_findings", []))

    with agent_span(
        "report_agent", SETTINGS.report_model, f"{len(findings)} findings"
    ) as span:
        aggregate = aggregate_findings(findings)
        span["tool_calls"].append("report_generator.aggregate_findings")

        if findings:
            llm = build_llm(SETTINGS.report_model)
            prompt = _PROMPT_PATH.read_text(encoding="utf-8")
            try:
                reply = llm.invoke(
                    [
                        SystemMessage(content=prompt),
                        HumanMessage(
                            content=(
                                f"Aggregate totals:\n```json\n{json.dumps(aggregate['totals'], indent=2)}\n```\n"
                                f"First 20 findings:\n```json\n{json.dumps(aggregate['ordered'][:20], indent=2)}\n```\n"
                                f"Write the executive summary now."
                            )
                        ),
                    ]
                )
                summary = (
                    reply.content if isinstance(reply.content, str) else str(reply.content)
                ).strip()
                if not summary or len(summary.split()) < 10:
                    summary = _fallback_summary(aggregate["totals"])
            except Exception as exc:
                _LOG.warning(f"Report LLM failed ({exc!r}); using deterministic summary.")
                summary = _fallback_summary(aggregate["totals"])
        else:
            summary = _fallback_summary(aggregate["totals"])

        artifact = generate_report(
            target_path=state["target_path"],
            findings=findings,
            executive_summary=summary,
        )
        span["tool_calls"].append("report_generator.generate_report")
        span["output_summary"] = (
            f"wrote {Path(artifact['markdown_path']).name} "
            f"({len(findings)} findings)"
        )

    return {
        "final_report_md": artifact["markdown"],
        "final_report_json": artifact["json"],
        "traces": [
            AgentTrace(
                agent="report_agent",
                model=SETTINGS.report_model,
                tool_calls=span["tool_calls"],
                input_summary=f"{len(findings)} findings",
                output_summary=span["output_summary"],
                duration_ms=span.get("duration_ms", 0),
            )
        ],
    }

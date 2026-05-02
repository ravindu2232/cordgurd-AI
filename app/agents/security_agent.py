"""SecurityAgent — owned by R.H.F. Hamna (IT22516916).

Walks every file in the Planner's plan, invokes the deterministic
``security_scanner`` tool, and asks a local SLM to annotate each raw pattern
hit with OWASP context and a minimal fix suggestion. The scanner guarantees
recall; the LLM adds reasoning depth.
"""
from __future__ import annotations

import json
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage

from app.config import SETTINGS
from app.llm import build_llm, extract_json
from app.logging_utils import agent_span, get_logger
from app.state import AgentTrace, Finding, GraphState
from app.tools.security_scanner import scan_file_for_vulnerabilities

_LOG = get_logger("security_agent")
_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "security.md"


def _fallback_findings(file: str, hits: list[dict]) -> list[dict]:
    """Build findings straight from scanner hits when the LLM is unavailable."""
    out: list[dict] = []
    for hit in hits:
        out.append(
            {
                "agent": "security",
                "file": file,
                "line": hit["line"],
                "rule_id": hit["rule_id"],
                "title": hit["title"],
                "severity": hit["severity"],
                "description": f"{hit['owasp']}: {hit['title']}",
                "suggestion": "Review the pattern and apply the OWASP-recommended mitigation.",
            }
        )
    return out


def security_agent(state: GraphState) -> dict:
    """Produce security findings for every file in the plan."""
    plan = state["plan"]
    prompt = _PROMPT_PATH.read_text(encoding="utf-8")
    llm = build_llm(SETTINGS.security_model)

    all_findings: list[Finding] = []
    tool_calls: list[str] = []

    with agent_span(
        "security_agent",
        SETTINGS.security_model,
        f"{len(plan.files_to_review)} files",
    ) as span:
        for entry in plan.files_to_review:
            abs_path = (Path(plan.target_path) / entry.path).resolve()
            try:
                hits = scan_file_for_vulnerabilities(str(abs_path))
            except FileNotFoundError as exc:
                _LOG.warning(f"Skipping {entry.path}: {exc}")
                continue
            tool_calls.append(f"security_scanner.scan_file_for_vulnerabilities({entry.path})")

            if not hits:
                continue

            per_file: list[dict] = []
            try:
                reply = llm.invoke(
                    [
                        SystemMessage(content=prompt),
                        HumanMessage(
                            content=(
                                f"Scanner hits for `{entry.path}`:\n"
                                f"```json\n{json.dumps(hits, indent=2)}\n```\n"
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
                _LOG.warning(f"LLM failed on {entry.path} ({exc!r}); using scanner fallback.")

            if not per_file:
                per_file = _fallback_findings(entry.path, hits)

            valid_rules = {h["rule_id"] for h in hits}
            for item in per_file:
                item["agent"] = "security"
                item["file"] = entry.path
                if item.get("rule_id") not in valid_rules:
                    continue
                try:
                    all_findings.append(Finding(**item))
                except Exception as exc:
                    _LOG.debug(f"Dropped malformed finding: {item} ({exc})")

        span["tool_calls"] = tool_calls
        span["output_summary"] = f"{len(all_findings)} findings"

    return {
        "security_findings": all_findings,
        "traces": [
            AgentTrace(
                agent="security_agent",
                model=SETTINGS.security_model,
                tool_calls=tool_calls,
                input_summary=f"{len(plan.files_to_review)} files",
                output_summary=f"{len(all_findings)} findings",
                duration_ms=span.get("duration_ms", 0),
            )
        ],
    }

"""PlannerAgent — owned by P.A.R.B. Subasingha (IT22098450, Team Leader).

This agent is the *coordinator* of the swarm. It perceives the target
codebase through the ``repo_scanner`` tool, then reasons (via a local SLM)
about which files are worth reviewing and in what order. The resulting
:class:`ReviewPlan` is the contract every downstream agent consumes.
"""
from __future__ import annotations

import json
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage

from app.config import SETTINGS
from app.llm import build_llm, extract_json
from app.logging_utils import agent_span, get_logger
from app.state import AgentTrace, FileEntry, GraphState, ReviewPlan
from app.tools.repo_scanner import scan_repository

_LOG = get_logger("planner_agent")
_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "planner.md"


def _load_prompt() -> str:
    return _PROMPT_PATH.read_text(encoding="utf-8").replace(
        "{max_files}", str(SETTINGS.max_files_to_review)
    )


def planner_agent(state: GraphState) -> dict:
    """Produce a :class:`ReviewPlan` from the target path.

    The node is deterministic in its tool call (``scan_repository``) and uses
    the LLM purely to rank and justify the selection. On any LLM failure we
    fall back to a lexical-order plan so the graph never halts.
    """
    target = state["target_path"]
    with agent_span("planner_agent", SETTINGS.planner_model, f"target={target}") as span:
        manifest: list[FileEntry] = scan_repository(
            target, max_files=SETTINGS.max_files_to_review * 4
        )
        span["tool_calls"].append("repo_scanner.scan_repository")

        if not manifest:
            plan = ReviewPlan(
                target_path=target,
                total_files=0,
                files_to_review=[],
                rationale="Target contains no reviewable source files.",
            )
            span["output_summary"] = "empty manifest"
            return {
                "plan": plan,
                "traces": [
                    AgentTrace(
                        agent="planner_agent",
                        model=SETTINGS.planner_model,
                        tool_calls=span["tool_calls"],
                        input_summary=f"target={target}",
                        output_summary="0 files",
                        duration_ms=0,
                    )
                ],
            }

        manifest_json = json.dumps(
            [m.model_dump() for m in manifest], indent=2
        )
        llm = build_llm(SETTINGS.planner_model)
        try:
            reply = llm.invoke(
                [
                    SystemMessage(content=_load_prompt()),
                    HumanMessage(
                        content=(
                            f"Target: {target}\n"
                            f"Manifest ({len(manifest)} files):\n{manifest_json}\n\n"
                            f"Return the review plan as JSON."
                        )
                    ),
                ]
            )
            raw = reply.content if isinstance(reply.content, str) else str(reply.content)
            data = extract_json(raw)
            valid_paths = {m.path for m in manifest}
            files_to_review = [
                FileEntry(**f)
                for f in data.get("files_to_review", [])
                if f.get("path") in valid_paths
            ][: SETTINGS.max_files_to_review]
            rationale = data.get("rationale", "").strip() or "Ranked by LOC and category."
        except Exception as exc:
            _LOG.warning(f"Planner LLM failed ({exc!r}); falling back to lexical plan.")
            files_to_review = [m for m in manifest if m.category == "source"][
                : SETTINGS.max_files_to_review
            ]
            rationale = "Fallback: source files in lexical order (LLM unavailable)."

        plan = ReviewPlan(
            target_path=target,
            total_files=len(manifest),
            files_to_review=files_to_review,
            rationale=rationale,
        )
        span["output_summary"] = (
            f"{len(files_to_review)}/{len(manifest)} files selected"
        )

    return {
        "plan": plan,
        "traces": [
            AgentTrace(
                agent="planner_agent",
                model=SETTINGS.planner_model,
                tool_calls=["repo_scanner.scan_repository"],
                input_summary=f"target={target}",
                output_summary=f"{len(files_to_review)} files",
                duration_ms=span.get("duration_ms", 0),
            )
        ],
    }

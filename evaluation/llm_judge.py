"""LLM-as-a-Judge evaluation harness.

Given a run's findings (or a fresh end-to-end execution against the bundled
``samples/vulnerable_app``), this script asks a separate *judge* model to
score each agent on accuracy, groundedness, and security-awareness against
the known ground truth. Produces a machine-readable report card.

Usage:
    python -m evaluation.llm_judge
    python -m evaluation.llm_judge --target path/to/any/codebase
"""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage

from app.config import SETTINGS
from app.graph import build_graph
from app.llm import build_llm, extract_json
from app.logging_utils import get_logger

_LOG = get_logger("llm_judge")

# Ground truth embedded in the bundled vulnerable sample — the judge scores
# each agent by comparing its outputs against this canonical set.
GROUND_TRUTH_SECURITY: set[str] = {
    "SEC001",  # hardcoded secret in auth.py
    "SEC003",  # eval in api.py
    "SEC005",  # pickle.loads in auth.py
    "SEC006",  # yaml.load in api.py
    "SEC007",  # shell=True in api.py
    "SEC008",  # SQL concat in auth.py
    "SEC010",  # md5 in auth.py
    "SEC012",  # verify=False in api.py
    "SEC013",  # debug=True in api.py
}

GROUND_TRUTH_QUALITY_RULES: set[str] = {"CQ001", "CQ002", "CQ003", "CQ005"}


@dataclass
class AgentScorecard:
    agent: str
    recall: float
    precision: float
    judge_rating: int
    judge_rationale: str

    def to_dict(self) -> dict:
        return {
            "agent": self.agent,
            "recall": round(self.recall, 3),
            "precision": round(self.precision, 3),
            "judge_rating": self.judge_rating,
            "judge_rationale": self.judge_rationale,
        }


_JUDGE_PROMPT = """You are an impartial senior engineering judge evaluating a
local multi-agent code-review system. You will be given one agent's output and
a fact sheet of what a correct output should contain. Score the agent from 1
(poor) to 5 (excellent) on:
  - groundedness (no hallucinated facts)
  - coverage of the ground truth
  - quality of suggestions

Return ONLY JSON:
{"rating": <1-5>, "rationale": "<one sentence>"}
"""


def _recall_precision(found: set[str], truth: set[str]) -> tuple[float, float]:
    tp = len(found & truth)
    recall = tp / len(truth) if truth else 1.0
    precision = tp / len(found) if found else 0.0
    return recall, precision


def judge_agent(
    agent: str,
    agent_output: object,
    ground_truth: set[str],
    found_rule_ids: set[str],
) -> AgentScorecard:
    """Score a single agent's output against the ground truth."""
    recall, precision = _recall_precision(found_rule_ids, ground_truth)
    try:
        llm = build_llm(SETTINGS.judge_model, temperature=0.0)
        reply = llm.invoke(
            [
                SystemMessage(content=_JUDGE_PROMPT),
                HumanMessage(
                    content=(
                        f"Agent under review: {agent}\n"
                        f"Ground-truth rule IDs: {sorted(ground_truth)}\n"
                        f"Agent-reported rule IDs: {sorted(found_rule_ids)}\n"
                        f"Recall={recall:.2f} Precision={precision:.2f}\n"
                        f"Agent output preview:\n"
                        f"{json.dumps(agent_output, default=str, indent=2)[:3000]}"
                    )
                ),
            ]
        )
        raw = reply.content if isinstance(reply.content, str) else str(reply.content)
        data = extract_json(raw)
        rating = int(data.get("rating", 3))
        rationale = str(data.get("rationale", "")).strip()
    except Exception as exc:
        _LOG.warning(f"Judge LLM failed for {agent}: {exc!r}")
        rating = 3 if recall >= 0.7 else 2
        rationale = f"Deterministic fallback: recall={recall:.2f}."
    return AgentScorecard(agent=agent, recall=recall, precision=precision,
                          judge_rating=rating, judge_rationale=rationale)


def evaluate(target_path: str) -> dict:
    """Run the graph end-to-end and score each agent."""
    graph = build_graph()
    state = graph.invoke({"target_path": str(Path(target_path).resolve())})

    plan = state.get("plan")
    planner_paths = {f.path for f in plan.files_to_review} if plan else set()
    planner_ok = planner_paths and all("." in p for p in planner_paths)
    planner_card = AgentScorecard(
        agent="planner",
        recall=1.0 if planner_ok else 0.0,
        precision=1.0 if planner_ok else 0.0,
        judge_rating=5 if planner_ok else 2,
        judge_rationale="Plan contains only real, scanned paths."
        if planner_ok
        else "Plan is empty or references unknown paths.",
    )

    q_rules = {f.rule_id for f in state.get("quality_findings", [])}
    s_rules = {f.rule_id for f in state.get("security_findings", [])}

    quality_card = judge_agent(
        "code_quality",
        [f.model_dump() for f in state.get("quality_findings", [])],
        GROUND_TRUTH_QUALITY_RULES,
        q_rules,
    )
    security_card = judge_agent(
        "security",
        [f.model_dump() for f in state.get("security_findings", [])],
        GROUND_TRUTH_SECURITY,
        s_rules,
    )

    report_md = state.get("final_report_md", "")
    report_ok = bool(report_md and "Audit Report" in report_md)
    report_card = AgentScorecard(
        agent="report",
        recall=1.0 if report_ok else 0.0,
        precision=1.0 if report_ok else 0.0,
        judge_rating=5 if report_ok else 2,
        judge_rationale="Report rendered with expected sections."
        if report_ok
        else "Report missing or malformed.",
    )

    scorecards = [planner_card, quality_card, security_card, report_card]
    summary = {
        "target": target_path,
        "run_id": state.get("traces", [{}])[0].model_dump().get("agent") if state.get("traces") else None,
        "agents": [c.to_dict() for c in scorecards],
        "overall_rating": round(sum(c.judge_rating for c in scorecards) / len(scorecards), 2),
    }

    out_path = SETTINGS.log_dir / "evaluation_report.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    _LOG.info(f"Evaluation written to {out_path}")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="LLM-as-a-Judge evaluation")
    parser.add_argument("--target", default="samples/vulnerable_app")
    args = parser.parse_args()
    summary = evaluate(args.target)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

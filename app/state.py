"""Global LangGraph state shared across all agents.

This module defines the single source of truth for data flowing through the
multi-agent pipeline. Each agent reads from and appends to this state, so the
graph preserves full context from perception (Planner) through synthesis
(Report).
"""
from __future__ import annotations

from typing import Annotated, Literal, TypedDict

from pydantic import BaseModel, Field

Severity = Literal["INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"]


class FileEntry(BaseModel):
    """A single file discovered by the Planner's repo scanner."""

    path: str = Field(..., description="Absolute or repo-relative path.")
    language: str = Field(..., description="Detected language, e.g. 'python'.")
    loc: int = Field(..., ge=0, description="Non-blank lines of code.")
    sha1: str = Field(..., description="SHA-1 content hash for integrity.")
    category: Literal["source", "test", "config", "docs", "other"] = "source"


class ReviewPlan(BaseModel):
    """The Planner agent's review plan handed to downstream agents."""

    target_path: str
    total_files: int
    files_to_review: list[FileEntry]
    rationale: str = Field(
        ..., description="Why the planner selected these files and this order."
    )


class Finding(BaseModel):
    """A single reviewer finding. All agents emit findings in this shape."""

    agent: Literal["quality", "security"]
    file: str
    line: int = Field(..., ge=0)
    rule_id: str
    title: str
    severity: Severity
    description: str
    suggestion: str = ""


class AgentTrace(BaseModel):
    """A structured record of one agent's turn — used for observability."""

    agent: str
    model: str
    tool_calls: list[str] = Field(default_factory=list)
    input_summary: str
    output_summary: str
    duration_ms: int
    ok: bool = True
    error: str | None = None


def _append(left: list, right: list) -> list:
    """Reducer — LangGraph merges state by concatenating lists."""
    return list(left) + list(right)


class GraphState(TypedDict, total=False):
    """The typed state object that flows through the LangGraph pipeline.

    Fields marked with the ``Annotated[..., _append]`` reducer are accumulated
    across nodes; other fields are overwritten by whichever node writes last.
    """

    target_path: str
    plan: ReviewPlan
    quality_findings: Annotated[list[Finding], _append]
    security_findings: Annotated[list[Finding], _append]
    final_report_md: str
    final_report_json: dict
    traces: Annotated[list[AgentTrace], _append]
    errors: Annotated[list[str], _append]

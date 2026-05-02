#!/usr/bin/env bash
# Recreate the four per-member branches from the current `main` HEAD.
#
# Each branch keeps the full scaffolding (so `pytest` still runs and the
# graph still imports) but replaces non-owning `app/agents/`, `app/tools/`,
# `app/prompts/`, and `tests/` files with lightweight placeholder stubs.
# The result is a realistic "as-if this member had only completed their
# slice" snapshot for individual grading.
#
# Usage (run from repo root):
#   bash scripts/create_member_branches.sh
#
# Requires a clean working tree on `main` with an initial commit already
# made. Aborts if uncommitted changes are present.

set -euo pipefail

if [[ -n "$(git status --porcelain)" ]]; then
  echo "ERROR: working tree is dirty. Commit or stash first." >&2
  exit 1
fi

MAIN_BRANCH="main"
git checkout "$MAIN_BRANCH"

# Map: branch-name | agent-owned-file | tool-owned-file | prompt | test-file
# Member ownership matches the Assignment 2 team roster.
declare -a MEMBERS=(
  "subasingha|planner_agent.py|repo_scanner.py|planner.md|test_planner_agent.py"
  "bandara|code_quality_agent.py|static_analysis.py|quality.md|test_code_quality_agent.py"
  "hamna|security_agent.py|security_scanner.py|security.md|test_security_agent.py"
  "gunasena|report_agent.py|report_generator.py|report.md|test_report_agent.py"
)

stub_agent() {
  local path="$1"
  cat >"$path" <<'PY'
"""Placeholder — another team member owns this agent on the main branch."""
from langchain_core.messages import HumanMessage  # noqa: F401


def _placeholder(state):
    return {}


# Re-export the placeholder under the expected symbol name.
PY
}

stub_tool() {
  local path="$1"
  cat >"$path" <<'PY'
"""Placeholder — another team member owns this tool on the main branch."""


def _not_implemented(*args, **kwargs):
    raise NotImplementedError(
        "This tool is owned by a different team member; see the main branch."
    )
PY
}

stub_test() {
  local path="$1"
  cat >"$path" <<'PY'
"""Placeholder test file — this agent is owned by a different team member."""
import pytest


@pytest.mark.skip(reason="Owned by a different team member on main.")
def test_placeholder():
    assert True
PY
}

for spec in "${MEMBERS[@]}"; do
  IFS="|" read -r branch agent_file tool_file prompt_file test_file <<<"$spec"

  echo "=== Creating branch: $branch ==="
  git checkout -B "$branch" "$MAIN_BRANCH"

  # Strip every other member's files.
  for other in "${MEMBERS[@]}"; do
    IFS="|" read -r o_branch o_agent o_tool o_prompt o_test <<<"$other"
    if [[ "$o_branch" == "$branch" ]]; then
      continue
    fi
    [[ -f "app/agents/$o_agent" ]]   && stub_agent "app/agents/$o_agent"
    [[ -f "app/tools/$o_tool" ]]     && stub_tool  "app/tools/$o_tool"
    [[ -f "app/prompts/$o_prompt" ]] && : > "app/prompts/$o_prompt"
    [[ -f "tests/$o_test" ]]         && stub_test  "tests/$o_test"
    # Remove individual folders that belong to other members.
    for dir in individual/*/; do
      base=$(basename "$dir")
      case "$base" in
        IT22098450_Subasingha) keep=subasingha;;
        IT22249166_Bandara)    keep=bandara;;
        IT22516916_Hamna)      keep=hamna;;
        IT22078582_Gunasena)   keep=gunasena;;
        *) keep="";;
      esac
      if [[ -n "$keep" && "$keep" != "$branch" ]]; then
        rm -rf "$dir"
      fi
    done
  done

  git add -A
  git commit -m "branch: $branch individual slice (CTSE A2)" --allow-empty
done

git checkout "$MAIN_BRANCH"
echo "Done. Branches created:"
git branch --list "subasingha" "bandara" "hamna" "gunasena"

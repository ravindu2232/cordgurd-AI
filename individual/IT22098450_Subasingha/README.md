# IT22098450 — P.A.R.B. Subasingha (Team Leader)

## Role in CodeGuardian
**PlannerAgent** — the coordinator of the multi-agent swarm. Ingests the
target codebase and produces a prioritized `ReviewPlan` consumed by the
downstream quality and security agents.

## My Deliverables (Assignment §"Individual Requirements")

| # | Requirement | File(s) in main repo |
|---|------|--------|
| 1 | **Agent built** | [app/agents/planner_agent.py](../../app/agents/planner_agent.py) |
| 2 | **Tool built** | [app/tools/repo_scanner.py](../../app/tools/repo_scanner.py) |
| 3 | **System prompt designed** | [app/prompts/planner.md](../../app/prompts/planner.md) |
| 4 | **Test cases** | [tests/test_planner_agent.py](../../tests/test_planner_agent.py) |

Mirror copies of my three core files are also kept in this folder so my
contribution can be audited in isolation:

- [agent.py](agent.py) — my PlannerAgent node
- [tool.py](tool.py) — my repo-scanner tool
- [test_agent.py](test_agent.py) — my property-based tests

## Agent Design (system prompt + constraints)
- **Persona:** senior staff engineer running triage — delegates, does not review.
- **Constraints:** must never hallucinate paths (hard-enforced by filtering
  LLM output against the scanned manifest); strict JSON output; capped at
  `MAX_FILES_TO_REVIEW` files.
- **Reasoning:** rank files by category + LOC + riskiness heuristics (e.g.
  a file importing `subprocess` or `pickle` floats to the top).

## Tool: `repo_scanner.scan_repository`
Deterministic directory walk producing typed `FileEntry` records with
language detection, LOC count, SHA-1 hash, and category. Skips common noise
(`.git`, `__pycache__`, `node_modules`, large binaries). Full type hints and
docstrings.

## Tests I Wrote
- `test_repo_scanner_finds_all_python_samples` — golden-path recall
- `test_repo_scanner_rejects_missing_path` — error contract
- `test_repo_scanner_rejects_non_directory` — error contract
- `test_planner_never_hallucinates_paths` — **property-based invariant**
- `test_planner_respects_max_files_cap` — property-based invariant
- `test_repo_scanner_classification_is_stable` — determinism check
- `test_planner_plan_schema` — Pydantic schema validation

## Challenges Faced
1. **SLM JSON drift** — local 14B models sometimes wrap JSON in prose.
   Solved by the shared `extract_json` helper (fences + balanced-brace
   fallback) and a lexical-order fallback plan.
2. **Path hallucination** — occasionally the model invented paths not in
   the manifest. Enforced as a hard filter at the agent boundary.
3. **Skip-list coverage** — first pass missed `dist/` and `.ruff_cache/`;
   extended the deny-list after noticing noisy runs on real repos.

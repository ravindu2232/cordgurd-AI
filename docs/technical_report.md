# CodeGuardian — Technical Report

**Course:** SE4010 — Current Trends in Software Engineering (Assignment 2)
**Institution:** Sri Lanka Institute of Information Technology
**Submission date:** 2026-04-24
**Team size:** 4

**Team**

| ID         | Name                | Agent / Tool          |
|------------|---------------------|-----------------------|
| IT22098450 | P.A.R.B. Subasingha | PlannerAgent + repo_scanner (Leader) |
| IT22249166 | R.M.M.P. Bandara    | CodeQualityAgent + static_analysis   |
| IT22516916 | R.H.F. Hamna        | SecurityAgent + security_scanner     |
| IT22078582 | R.M.K.N. Gunasena   | ReportAgent + report_generator       |

**GitHub:** _replace with the repo URL after the first push — see `scripts/create_member_branches.sh`_

---

## 1. Problem Domain

Manual code review is slow, inconsistent, and expensive. Teams frequently
ship Python services with well-known classes of defect — hardcoded secrets,
SQL built by string concatenation, unsafe deserialization, and missing
documentation — that an automated reviewer can catch in seconds. Commercial
solutions (SonarQube Cloud, Snyk) exist but are cloud-hosted and require
shipping proprietary source over the wire, which regulated teams cannot do.

**CodeGuardian** solves this with an entirely local multi-agent system that
performs a staged audit of any Python codebase and produces a prioritized
Markdown + JSON report. Because every agent runs on a local Ollama SLM,
no source code ever leaves the developer's machine.

The problem is deliberately multi-step: (i) perceive the codebase, (ii)
classify and prioritize files, (iii) review for maintainability, (iv)
scan for security, and (v) synthesize a human-readable report. This maps
cleanly to a 4-agent pipeline and rules out the "single super-prompt"
shortcut the brief forbids.

## 2. System Architecture

### 2.1 Multi-Agent Architecture

Four agents compose a **Coordinator → Worker → Worker → Synthesizer**
pipeline orchestrated by **LangGraph**:

| # | Agent              | Owner       | Role                                      | Model              |
|---|--------------------|-------------|-------------------------------------------|--------------------|
| 1 | PlannerAgent       | Subasingha  | Scans repo, ranks files, emits ReviewPlan | `qwen2.5:14b`      |
| 2 | CodeQualityAgent   | Bandara     | Reviews quality, emits Findings           | `qwen2.5-coder:7b` |
| 3 | SecurityAgent      | Hamna       | Scans for OWASP issues, emits Findings    | `qwen2.5-coder:7b` |
| 4 | ReportAgent        | Gunasena    | Aggregates and synthesizes final report   | `qwen2.5:14b`      |

Workflow diagram: [`docs/architecture.md`](architecture.md) (Mermaid).

### 2.2 State Management

`GraphState` (in `app/state.py`) is a typed dictionary whose list-valued
fields (`quality_findings`, `security_findings`, `traces`, `errors`) carry
an **append reducer** (`Annotated[list[X], _append]`). Scalar fields
(`plan`, `final_report_md`, `final_report_json`) are written exactly once.
LangGraph's scheduler guarantees context is preserved across the entire
DAG — no hand-rolled context passing.

All data shapes are enforced by **Pydantic v2** models (`FileEntry`,
`ReviewPlan`, `Finding`, `AgentTrace`). Malformed LLM output never reaches
downstream nodes — it is either corrected, dropped with a log entry, or
replaced by a deterministic fallback.

### 2.3 Observability (LLMOps / AgentOps)

`app/logging_utils.py` provides:

- **`agent_span(agent, model, input_summary)`** — context manager that
  emits `agent.start` and `agent.end` events with wall-clock duration,
  tool-call list, output preview, and error (if any).
- **`trace_tool_call(tool, args, result_summary)`** — one event per tool
  invocation.

All events land in `logs/trace-<ts>-<run_id>.jsonl` and are mirrored to
the console via Rich. Sample trace record:

```json
{"ts":"2026-04-24T12:34:56.789Z","run_id":"ab12cd34","event":"agent.end",
 "agent":"security_agent","model":"qwen2.5-coder:7b","duration_ms":6821,
 "tool_calls":["security_scanner.scan_file_for_vulnerabilities(auth.py)"],
 "output":"8 findings","ok":true,"error":null}
```

## 3. Agent Design

Each agent ships with a dedicated Markdown prompt (`app/prompts/*.md`)
encoding persona, goal, constraints, and output schema. All four prompts
enforce **strict JSON output** and explicit rule-id vocabularies to
eliminate drift across SLM turns.

### 3.1 PlannerAgent (Subasingha)

- **Persona:** senior engineer running review triage.
- **Constraint:** may only reference files in the scanned manifest
  (hard-filtered at the agent boundary — no hallucinated paths).
- **Fallback:** lexical order of `source` category files if LLM output is
  unparseable, so the pipeline never halts.

### 3.2 CodeQualityAgent (Bandara)

- **Persona:** meticulous Python reviewer (no style bike-shedding).
- **Constraint:** closed set of rule IDs `CQ001…CQ007`; every finding must
  cite an AST-reported line.
- **Fallback:** deterministic rule-based findings derived directly from
  the analyzer report.

### 3.3 SecurityAgent (Hamna)

- **Persona:** offensive-security-aware reviewer, defensive tone.
- **Constraint:** may only emit findings with rule IDs returned by the
  scanner; can downgrade severity by one tier for test-only code.
- **Fallback:** raw scanner hits wrapped as findings with a generic OWASP
  mitigation sentence.

### 3.4 ReportAgent (Gunasena)

- **Persona:** engineering manager writing a one-page audit memo.
- **Constraint:** prose output only (4–8 sentences); every claim must be
  grounded in the pre-aggregated totals.
- **Fallback:** deterministic template summary that cites the same totals.

## 4. Custom Tools

All tools are pure Python, fully type-hinted, and carry Google-style
docstrings. Every tool has a matched ownership (one per member).

| Tool                        | Owner       | Function |
|-----------------------------|-------------|----------|
| `repo_scanner`              | Subasingha  | Walks dir, classifies files, SHA-1 hashes, returns `list[FileEntry]` |
| `static_analysis`           | Bandara     | AST-based complexity + docstring + unused-import + magic-number detection |
| `security_scanner`          | Hamna       | 13 OWASP regex rules; skips comment lines; returns raw hits |
| `report_generator`          | Gunasena    | Aggregates findings + renders Markdown + JSON to disk |

### 4.1 Example tool usage (live)

```python
>>> from app.tools.repo_scanner import scan_repository
>>> entries = scan_repository("samples/vulnerable_app")
>>> entries[0]
FileEntry(path='api.py', language='python', loc=22,
          sha1='2f4c…', category='source')
```

```python
>>> from app.tools.security_scanner import scan_file_for_vulnerabilities
>>> scan_file_for_vulnerabilities("samples/vulnerable_app/auth.py")
[{'rule_id': 'SEC001', 'line': 6, 'severity': 'HIGH', ...},
 {'rule_id': 'SEC008', 'line': 14, 'severity': 'HIGH', ...},
 ...]
```

## 5. Evaluation Methodology

Three layers of validation:

1. **Unified pytest harness** — `tests/` mirrors the team structure, with
   one file per agent. Each member contributed their own cases. Tests cover
   happy paths, error contracts, golden-path recall on the bundled
   vulnerable fixture, and the deterministic fallback paths.
2. **Property-based tests (Hypothesis)** — `evaluation/property_tests.py`
   fuzzes the two scanner tools with random text payloads; asserts the
   tools never crash and always return the documented schema.
3. **LLM-as-a-Judge** — `evaluation/llm_judge.py` runs the full graph
   end-to-end against the known-bad sample, computes per-agent recall and
   precision against a ground-truth rule set, and asks a separate judge
   model (`qwen2.5:14b`) to rate each agent 1–5 on groundedness, coverage,
   and suggestion quality. Results land in `logs/evaluation_report.json`.

### Reliability posture

- Every agent has a deterministic fallback so the pipeline cannot halt on
  transient LLM errors.
- Every LLM JSON blob flows through `extract_json`, which handles fenced
  output + balanced-brace extraction.
- State reducers are append-only for list fields — parallel or reordered
  agent execution cannot clobber evidence.

## 6. Individual Contributions

See the per-member folders under `individual/` for detailed READMEs,
mirrored source files, and tests per team member. Summary:

| Member       | Agent              | Tool                | Test file                              |
|--------------|--------------------|---------------------|----------------------------------------|
| Subasingha   | planner_agent.py   | repo_scanner.py     | test_planner_agent.py                  |
| Bandara      | code_quality_agent.py | static_analysis.py | test_code_quality_agent.py             |
| Hamna        | security_agent.py  | security_scanner.py | test_security_agent.py                 |
| Gunasena     | report_agent.py    | report_generator.py | test_report_agent.py                   |

## 7. Challenges & Lessons

- **SLM JSON drift** is the single biggest recurring issue with local 7B/14B
  models. Addressed via a shared `extract_json` helper and per-agent
  deterministic fallbacks.
- **Prompt-level constraint enforcement is necessary but not sufficient.**
  Every hard constraint (no hallucinated paths, closed rule-id set) is also
  enforced in code at the agent boundary.
- **Framework choice matters.** LangGraph's typed state + reducers removed
  an entire category of bugs we hit early with ad-hoc dict-passing.

## 8. GitHub Repository

_Fill in once pushed._ The main branch contains the complete merged system;
four member branches (`subasingha`, `bandara`, `hamna`, `gunasena`)
simulate each student's individual contribution slice. See
`scripts/create_member_branches.sh`.

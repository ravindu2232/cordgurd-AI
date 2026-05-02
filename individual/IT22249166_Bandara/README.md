# IT22249166 — R.M.M.P. Bandara

## Role in CodeGuardian
**CodeQualityAgent** — reviews every file chosen by the Planner for
maintainability issues (docstrings, complexity, long functions, unused
imports, magic numbers). Grounds every finding in the deterministic AST
analyzer so the SLM cannot hallucinate line numbers.

## My Deliverables

| # | Requirement | File(s) in main repo |
|---|------|--------|
| 1 | **Agent built** | [app/agents/code_quality_agent.py](../../app/agents/code_quality_agent.py) |
| 2 | **Tool built** | [app/tools/static_analysis.py](../../app/tools/static_analysis.py) |
| 3 | **System prompt designed** | [app/prompts/quality.md](../../app/prompts/quality.md) |
| 4 | **Test cases** | [tests/test_code_quality_agent.py](../../tests/test_code_quality_agent.py) |

Mirror copies:
- [agent.py](agent.py), [tool.py](tool.py), [test_agent.py](test_agent.py)

## Agent Design
- **Persona:** meticulous Python reviewer, facts-only, no style bike-shedding.
- **Constraints:** every finding must cite a line reported by the AST tool;
  closed set of `rule_id`s (`CQ001…CQ007`); severity ladder is deterministic
  from complexity scores.
- **Reasoning:** the LLM maps analyzer output → prioritized findings with a
  single-sentence fix suggestion per issue.

## Tool: `static_analysis.analyze_python_file`
Uses the Python `ast` module to compute per-function cyclomatic complexity
(via a custom visitor), flag missing docstrings at module + function level,
detect unused imports (import name vs referenced name sets), surface magic
numbers, and catch `SyntaxError` gracefully.

## Tests I Wrote
- `test_analyzer_rejects_non_python` + `test_analyzer_rejects_missing_file` — error contracts
- `test_analyzer_detects_missing_docstrings` — golden-path recall
- `test_analyzer_flags_unused_imports` — golden-path recall
- `test_analyzer_flags_magic_numbers` — golden-path recall
- `test_analyzer_detects_high_complexity` — complexity threshold
- `test_fallback_produces_valid_findings` — **property-based invariant**
- `test_fallback_reports_syntax_errors` — parse-error path

## Challenges Faced
1. **Cyclomatic-complexity implementation** — no off-the-shelf dependency
   was allowed, so wrote a `ast.NodeVisitor` subclass that tracks a scope
   stack. Validated against the hand-crafted `compute_score` function in
   `samples/vulnerable_app/auth.py`.
2. **False-positive magic numbers** — built an allowlist `{0, 1, -1, 2, 10,
   100, 1000}` after noise from loop counters.
3. **Unused-import detection with attribute access** — early version missed
   `obj.x` references; fixed by walking `ast.Attribute` chains back to the
   root `ast.Name`.

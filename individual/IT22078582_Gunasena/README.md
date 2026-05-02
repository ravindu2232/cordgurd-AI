# IT22078582 — R.M.K.N. Gunasena

## Role in CodeGuardian
**ReportAgent** — the synthesizer. Aggregates every finding produced by the
Quality and Security agents, asks a local SLM to write a short executive
summary grounded in the totals, and persists both Markdown and JSON audit
artifacts to disk.

## My Deliverables

| # | Requirement | File(s) in main repo |
|---|------|--------|
| 1 | **Agent built** | [app/agents/report_agent.py](../../app/agents/report_agent.py) |
| 2 | **Tool built** | [app/tools/report_generator.py](../../app/tools/report_generator.py) |
| 3 | **System prompt designed** | [app/prompts/report.md](../../app/prompts/report.md) |
| 4 | **Test cases** | [tests/test_report_agent.py](../../tests/test_report_agent.py) |

Mirror copies:
- [agent.py](agent.py), [tool.py](tool.py), [test_agent.py](test_agent.py)

## Agent Design
- **Persona:** engineering manager writing a one-page audit memo — factual,
  no marketing language.
- **Constraints:** output is prose only (4–8 sentences); must ground every
  claim in the pre-aggregated totals; cannot introduce findings not already
  in the list.
- **Reasoning:** totals + top-20 findings go in as context; the SLM summarises;
  a deterministic fallback summary activates when the LLM misbehaves.

## Tool: `report_generator`
Two entry points:
- `aggregate_findings(findings)` — computes totals by severity, by agent,
  per-file rollups, ordered list, and a risk score
  (`10·CRITICAL + 5·HIGH + 2·MEDIUM + LOW`).
- `generate_report(...)` — renders Markdown (executive summary, severity
  breakdown table, per-file finding tables) and JSON, then writes both to
  `reports/audit-<ts>.{md,json}`.

## Tests I Wrote
- `test_aggregate_totals` — counts and risk-score math
- `test_aggregate_ordering_is_severity_first` — ordering contract
- `test_generate_report_writes_both_artifacts` — file-write contract
- `test_report_contains_every_finding` — **property: no finding is dropped**
- `test_empty_findings_produces_clean_summary` — edge case
- `test_fallback_summary_mentions_counts` — deterministic fallback sanity

## Challenges Faced
1. **Severity ordering** — first version sorted by file then severity; fixed
   to sort by severity first so the report reads top-down in priority order.
2. **Markdown pipe escaping** — literal `|` characters inside `suggestion`
   broke the Markdown table; escaped them before rendering.
3. **SLM drift on short prose outputs** — local models sometimes returned
   one-word summaries. Added a minimum-length guard that falls back to the
   deterministic summary.

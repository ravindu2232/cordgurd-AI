# CodeGuardian — 4-Minute Demo Script

Stay **under 5 minutes**. Target is 3:45 with buffer.

## 0:00 – 0:20 — Title & Team
- Show README.md on-screen. Read project name + 4 team members + IDs.
- One sentence: "Local multi-agent code audit using LangGraph + Ollama,
  zero cloud APIs."

## 0:20 – 0:50 — The Problem
- Flash the Mermaid diagram from `docs/architecture.md`.
- Say: "A reviewer in four stages — Plan, Quality, Security, Report. Each
  stage is a separate agent with its own tool."

## 0:50 – 1:20 — Show the Models Running Locally
```bash
ollama list
```
- Point to `qwen2.5:14b` and `qwen2.5-coder:7b`. Emphasize: "both are
  local, no API keys."

## 1:20 – 2:00 — Sample Input
- Open `samples/vulnerable_app/auth.py` — scroll through the deliberate
  bugs: hardcoded secret, SQL concat, `pickle.loads`, MD5.
- Open `samples/vulnerable_app/api.py` — point at `eval`, `yaml.load`,
  `shell=True`, `verify=False`, `debug=True`.

## 2:00 – 3:20 — Live Run
```bash
python main.py
```
- Watch the Rich console: each of the four agents logs start/end with the
  model and duration.
- When the run finishes, show the severity-breakdown table and agent-trace
  table the CLI prints.

## 3:20 – 3:45 — Inspect Outputs
- Open the freshly-written `reports/audit-*.md` — show executive summary,
  severity table, per-file findings with suggestions.
- Open the JSONL trace under `logs/trace-*.jsonl` — point at one `agent.end`
  record to prove every tool call and duration is captured (observability).

## 3:45 – 4:00 — Tests + Evaluation
```bash
pytest -v tests/
python -m evaluation.llm_judge
```
- Show the green test pass and the judge scorecard printed at the end.

## 4:00 — Close
- One sentence: "Every member owns one agent, one tool, and their own
  tests. The full rubric mapping is in the README."

## Recording checklist
- [ ] Terminal font at least 16pt for legibility.
- [ ] Close unrelated tabs / apps.
- [ ] Narrate every visible command — don't rely on silent screen reading.
- [ ] Final check: total length under 5:00.

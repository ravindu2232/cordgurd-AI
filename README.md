# CodeGuardian — Autonomous Multi-Agent Code Audit (SE4010 CTSE Assignment 2)

A **100% local, zero-cloud** Multi-Agent System that automates the full
code-review pipeline for a Python codebase:

```
┌──────────┐   ┌──────────────┐   ┌───────────┐   ┌────────┐
│ Planner  │──▶│ CodeQuality  │──▶│ Security  │──▶│ Report │
│ (Leader) │   │   Reviewer   │   │  Auditor  │   │ Writer │
└──────────┘   └──────────────┘   └───────────┘   └────────┘
     │                │                  │              │
  repo_scanner   static_analysis   security_scanner  report_generator
```

- **Orchestrator:** [LangGraph](https://langchain-ai.github.io/langgraph/)
- **LLM Engine:** [Ollama](https://ollama.com) (local SLMs — `qwen2.5:14b`, `qwen2.5-coder:7b`)
- **No paid APIs** (OpenAI/Anthropic are **strictly prohibited** by the brief)

## Team

| Student ID   | Name                | Role / Agent                        |
|--------------|---------------------|-------------------------------------|
| IT22098450   | P.A.R.B. Subasingha | **Team Leader** — PlannerAgent + repo_scanner |
| IT22249166   | R.M.M.P. Bandara    | CodeQualityAgent + static_analysis  |
| IT22516916   | R.H.F. Hamna        | SecurityAgent + security_scanner    |
| IT22078582   | R.M.K.N. Gunasena   | ReportAgent + report_generator      |

Per-member deliverables live under [`individual/`](individual/).

## Prerequisites

```bash
# 1. Install Ollama (https://ollama.com) and pull the models used by the swarm
ollama pull qwen2.5:14b
ollama pull qwen2.5-coder:7b

# 2. Create a virtual environment and install Python deps
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate
pip install -r requirements.txt

# 3. Copy the env template (no secrets required)
cp .env.example .env   # or: copy .env.example .env  (Windows)
```

## Running

```bash
# Audit the bundled sample (deliberately vulnerable demo app)
python main.py

# Audit any Python project
python main.py /path/to/your/codebase
```

Outputs:
- Rich console trace while agents run.
- `reports/audit-<timestamp>.md` + `.json` — final audit artifact.
- `logs/trace-<timestamp>-<run_id>.jsonl` — full AgentOps trace (inputs,
  tool calls, outputs, durations per agent).

## Testing

```bash
# Unified harness (every member's tests)
pytest -v

# Member-specific test slices
pytest tests/test_planner_agent.py       # Subasingha
pytest tests/test_code_quality_agent.py  # Bandara
pytest tests/test_security_agent.py      # Hamna
pytest tests/test_report_agent.py        # Gunasena

# Hypothesis property-based fuzz pass
pytest evaluation/property_tests.py

# LLM-as-a-Judge end-to-end evaluation (requires Ollama running)
python -m evaluation.llm_judge
```

## Repository Layout

```
ctse_assignemnt_2_templete/
├── app/
│   ├── agents/             # 4 agents (one per team member)
│   │   ├── planner_agent.py
│   │   ├── code_quality_agent.py
│   │   ├── security_agent.py
│   │   └── report_agent.py
│   ├── tools/              # 4 custom Python tools (one per team member)
│   │   ├── repo_scanner.py
│   │   ├── static_analysis.py
│   │   ├── security_scanner.py
│   │   └── report_generator.py
│   ├── prompts/            # System prompts for each agent (markdown)
│   ├── state.py            # Typed global state + Pydantic schemas
│   ├── graph.py            # LangGraph wiring
│   ├── llm.py              # ChatOllama factory + robust JSON extraction
│   ├── logging_utils.py    # AgentOps tracing + Rich console
│   └── config.py           # Settings loaded from .env
├── tests/                  # Unified test harness — one file per agent
├── evaluation/             # LLM-as-Judge + Hypothesis property tests
├── individual/             # Per-member proof-of-contribution folders
├── samples/vulnerable_app/ # Known-bad fixture used by tests + demo
├── docs/                   # Technical report + architecture diagram
├── main.py                 # CLI entry point
├── requirements.txt
├── .env.example
└── README.md
```

## Branching Strategy

- **`main`** — the complete, merged system (what is graded).
- **`subasingha`** — Subasingha's individual branch (Planner).
- **`bandara`** — Bandara's individual branch (CodeQuality).
- **`hamna`** — Hamna's individual branch (Security).
- **`gunasena`** — Gunasena's individual branch (Report).

Each member branch simulates the state of the repo with only that member's
contributions. To recreate the branches from a fresh clone, run:

```bash
bash scripts/create_member_branches.sh
```

## Rubric Coverage (target: 100%)

| Criterion                                  | Weight | Where it's satisfied |
|--------------------------------------------|--------|----------------------|
| Problem Definition & System Architecture   | 10%    | `docs/technical_report.md`, `docs/architecture.md` |
| Multi-Agent Orchestration (3–4 agents)     | 15%    | `app/graph.py` + `app/agents/*.py` (4 agents via LangGraph) |
| Tool Development & Integration             | 10%    | `app/tools/*.py` (4 custom typed tools) |
| State Management & Observability           | 10%    | `app/state.py` (typed state + reducers) + `app/logging_utils.py` (JSONL trace) |
| System Demonstration                       | 5%     | `docs/demo_script.md` (4-min script) |
| Testing & Evaluation                       | 10%    | `tests/` + `evaluation/llm_judge.py` + Hypothesis |
| Individual Agent Design (×4)               | 20%    | One agent per member + dedicated prompt + individual README |
| Individual Custom Tool (×4)                | 20%    | One tool per member with full type hints + docstrings |

## License

Educational use only — SE4010 CTSE coursework, SLIIT 2026.

# Demo scripts — for the Technical Report screenshots

Each script prints a self-contained Rich-formatted output suitable for a
screenshot. Maximize the terminal window for best results.

## Prerequisites

```bash
pip install -r requirements.txt
```

Run all commands from the **project root** (`G:/My Drive/ctse_assignemnt_2_templete`).

On Windows PowerShell, set UTF-8 once per session so the Rich output renders cleanly:

```powershell
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8       = "1"
$env:PYTHONPATH       = "."
```

Or in bash / Git Bash:

```bash
export PYTHONIOENCODING=utf-8 PYTHONUTF8=1 PYTHONPATH=.
```

---

## 1. Example Tool Usage  →  `demo_tool_usage.py`

Runs all four custom tools directly (no LLM). Shows raw `FileEntry` objects
from the Repo Scanner, the AST analysis dict from Static Analysis, the
OWASP-tagged list from the Security Scanner, and the aggregate summary +
report paths from the Report Generator.

```bash
python demos/demo_tool_usage.py
```

**Screenshot this for:** Section *"Example Tool Usage"*.

---

## 2. Global State Structure  →  `demo_global_state.py`

Inspects `app.state.GraphState` via reflection, prints every key with its
`Annotated[..., reducer]` type, then prints the Pydantic schemas
(`FileEntry`, `ReviewPlan`, `Finding`, `AgentTrace`) and a fully-populated
example state JSON.

```bash
python demos/demo_global_state.py
```

**Screenshot this for:** Section *"Global State Structure"*.

---

## 3. LLMOps / AgentOps Observability  →  `demo_observability.py`

Emits 3 simulated agent spans (planner → code_quality → security), each
with a tool-call trace. Then tails the live JSONL trace file written to
`logs/`, and prints an aggregate summary table (events × agents) plus a
listing of every trace file recorded so far.

```bash
python demos/demo_observability.py
```

**Screenshot this for:** Section *"LLMOps / AgentOps Observability"*.

---

## How to capture a clean screenshot (Windows)

1. Open **Windows Terminal** (not the legacy console).
2. Maximize the window.
3. Set the colour scheme to *One Half Dark* or *Campbell* for a clean look.
4. Run the demo command.
5. Press `Win + Shift + S` and drag-select the output region.
6. Paste into the report (or save with `Ctrl + S` from Snip & Sketch).

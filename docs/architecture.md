# CodeGuardian — System Architecture

## Agent Topology (Coordinator → Worker → Worker → Synthesizer)

```mermaid
flowchart LR
    U([User / CLI]) -->|target_path| P[PlannerAgent<br/>Subasingha]
    P -->|ReviewPlan| Q[CodeQualityAgent<br/>Bandara]
    P -->|ReviewPlan| S[SecurityAgent<br/>Hamna]
    Q -->|quality_findings| R[ReportAgent<br/>Gunasena]
    S -->|security_findings| R
    R -->|final_report_md / json| D([Disk: reports/])

    subgraph Tools
      T1[(repo_scanner)]:::tool
      T2[(static_analysis)]:::tool
      T3[(security_scanner)]:::tool
      T4[(report_generator)]:::tool
    end

    P -. uses .-> T1
    Q -. uses .-> T2
    S -. uses .-> T3
    R -. uses .-> T4

    subgraph State[LangGraph State Store]
      ST[target_path<br/>plan<br/>quality_findings[]<br/>security_findings[]<br/>traces[]]
    end

    P <--> ST
    Q <--> ST
    S <--> ST
    R <--> ST

    classDef tool fill:#ffe8b3,stroke:#b77,stroke-width:1px;
```

> Note: The compiled graph edges execute sequentially
> (`planner → quality → security → report`). The diagram shows quality and
> security as siblings because they share the plan input and both feed the
> reporter; LangGraph's append-reducer on `quality_findings` and
> `security_findings` preserves both without races.

## State Contract

```python
class GraphState(TypedDict, total=False):
    target_path: str
    plan: ReviewPlan
    quality_findings: Annotated[list[Finding], _append]
    security_findings: Annotated[list[Finding], _append]
    final_report_md: str
    final_report_json: dict
    traces: Annotated[list[AgentTrace], _append]
    errors: Annotated[list[str], _append]
```

List fields use an **append reducer**, so every agent accumulates evidence
without overwriting its peers. Scalar fields (`plan`, `final_report_md`) are
written exactly once by their owning agent.

## Observability

Every agent invocation is wrapped in an `agent_span` context manager that
emits two artifacts:

1. A **Rich console line** with the agent name, model, duration, and status.
2. A **JSONL trace record** appended to
   `logs/trace-<YYYYMMDD-HHMMSS>-<run_id>.jsonl` with:
   - `event` — one of `agent.start`, `agent.end`, `tool.call`
   - `agent`, `model`, `duration_ms`, `tool_calls[]`, `input`, `output`, `ok`, `error`

The full trace is post-processable (e.g. with `jq`) and included in the
final `AgentTrace` list inside `GraphState` for in-memory inspection.

## Framework Choice Rationale (LangGraph)

| Need                              | Why LangGraph wins                                    |
|-----------------------------------|-------------------------------------------------------|
| Typed, reducer-driven shared state| First-class `TypedDict` + `Annotated[..., reducer]`   |
| Deterministic edges               | Declarative DAG — unlike CrewAI's implicit routing    |
| Ollama compatibility              | `langchain-ollama` is a direct binding (no proxy)     |
| Graph visualisation               | `graph.get_graph().draw_mermaid()` for free diagrams  |
| Checkpointing / resumability      | Built-in, useful for long audits on real codebases    |

## Security & Privacy Posture

- Zero outbound network calls from any agent or tool. Only localhost:11434
  (Ollama) is contacted.
- The `security_scanner` tool **never executes** scanned code — regex-only
  static inspection.
- No secrets are required to run. `.env` contains only model names and
  runtime knobs.

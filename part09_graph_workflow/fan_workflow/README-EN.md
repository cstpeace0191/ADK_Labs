# fan_workflow — Parallel Execution (Fan-Out) and Aggregation (Fan-In) Graph

A pattern that delivers the same input to multiple worker nodes at once, processes it in parallel, and then merges the results into a single dictionary (`JoinNode`).

---

## 1. Graph Structure

```
                  ┌──▶ worker_weather ──┐
[START] ──▶ split ┼──▶ worker_traffic ──┼──▶ JoinNode ──▶ [END]
                  └──▶ worker_news    ──┘
```

- **Entry point**: `root_agent` in `agent.py`
- **Core mechanism**:
  - `JoinNode` waits for all preceding parallel branches to finish, then collects the results and passes them to the next node as an aggregated dictionary.

---

## 2. How to Run

🟢 **Runs without an LLM key.**

```bash
cd part09_graph_workflow
uv run run_workflows.py fan
```

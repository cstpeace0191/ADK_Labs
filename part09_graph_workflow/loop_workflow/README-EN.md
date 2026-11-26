# loop_workflow — Repeat and Retry (Back-Edge) Graph

A cyclic graph pattern that repeatedly runs by following a back-edge to a previous node until a specific condition is met.

---

## 1. Graph Structure

```
         ┌────────────────────────┐ (RETRY)
         ▼                        │
[START] ──▶ generate ──▶ evaluate ┴── (PASS) ──▶ [END]
```

- **Entry point**: `root_agent` in `agent.py`
- **Exit condition**:
  - When the `evaluate` node reaches a passing score or exceeds the maximum number of retries, it emits `route="PASS"` to prevent an infinite loop and terminate.

---

## 2. How to Run

🟢 **Runs without an LLM key.**

```bash
cd part09_graph_workflow
uv run run_workflows.py loop
```

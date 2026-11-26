# route_workflow — Conditional Routing Branch Graph

A graph pattern that dynamically routes to an automatic-approval branch or a manual-review branch depending on the input amount.

---

## 1. Graph Structure

```
                  ┌── [AUTO] ──▶ auto_approve ──▶ [END]
[START] ──▶ route ┤
                  └── [REVIEW] ─▶ manual_review ─▶ [END]
```

- **Entry point**: `root_agent` in `agent.py`
- **Routing implementation**:
  ```python
  def route(node_input: str):
      amount = int(node_input)
      if amount <= 100:
          return Event(route="AUTO", output=amount)
      return Event(route="REVIEW", output=amount)

  edges = [
      ("START", route),
      (route, {"AUTO": auto_approve, "REVIEW": manual_review}),
  ]
  ```

---

## 2. How to Run

🟢 **Runs offline immediately without an LLM API key.**

```bash
cd part09_graph_workflow
uv run run_workflows.py route
```

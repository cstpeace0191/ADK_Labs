# seq_workflow — Sequential Execution Graph Workflow

The most basic pipeline graph, which connects plain function nodes and an LLM Agent node in a single line and processes them step by step.

---

## 1. Graph Structure

```
[START] ──▶ parse_query ──▶ fetch_data ──▶ llm_summary (Agent) ──▶ [END]
```

- **Entry point**: `root_agent` (`seq_demo`) in `agent.py`
- **Data passing between nodes**:
  - The city information extracted by `parse_query` is passed as the argument to the next function, `fetch_data`, and the final data flows into the LLM agent's prompt to produce a summary response.

---

## 2. How to Run

Run from the `part09_graph_workflow` folder (🔑 Gemini key required):

```bash
cd part09_graph_workflow
uv run run_workflows.py seq
```

# dynamic_parallel — Dynamic Parallel Worker Workflow

A lab that dynamically creates worker nodes to match the size of the input item list (e.g., three research topics), runs them in parallel, and synthesizes the results.

---

## 1. How It Works

- **Entry point**: `root_agent` in `agent.py`
- **Execution flow**:
  1. Input: `ADK, LangGraph, AutoGen`
  2. A split node extracts the three topics and dynamically creates a worker node for each
  3. Runs the research in parallel using `asyncio.gather` (12 in-depth analyses in total)
  4. Extracts the top-scoring items and produces a final summary report

---

## 2. How to Run

🟢 **Runs without an LLM key.**

```bash
cd part10_dynamic_hitl
uv run run_part10.py
```

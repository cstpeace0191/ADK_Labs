# dynamic_workflow — Runtime Dynamic Node Creation Workflow

A pattern that, instead of a fixed graph definition, dynamically creates and runs nodes at runtime according to the data or number of steps to be processed.

---

## 1. How It Works

- **Entry point**: `root_agent` in `agent.py`
- **Execution principle**:
  - Based on the user input, the required computation steps (e.g., `x^2`, `x+1`) are dynamically instantiated at runtime and chained into a sequential pipeline to compute the final result.

---

## 2. How to Run

🟢 **Runs without an LLM key.**

```bash
cd part10_dynamic_hitl
uv run run_part10.py
```

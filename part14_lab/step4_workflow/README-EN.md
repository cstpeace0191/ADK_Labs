# step4_workflow — Step 4: Academic Inquiry Routing Graph Workflow

Instead of a single agent, a graph workflow that analyzes the intent of the query and branches deterministically to grade lookup, enrollment lookup, or general academic regulation response nodes.

---

## 1. How It Works

- **Entry point**: `root_agent` (`academic_workflow`) in `agent.py`
- **Graph branching flow**:
  - `classify_intent`: classifies the user query as `GRADES`, `COURSES`, or `GENERAL`
  - Based on the classification, it routes immediately to a dedicated function node and returns data quickly and accurately

---

## 2. How to Run

🟢 **Runs offline immediately without an LLM key.**

```bash
cd part14_lab
uv run run_lab.py 4
```

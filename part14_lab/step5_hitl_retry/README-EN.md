# step5_hitl_retry — Step 5: HITL Approval Gate and Retry for Grade Corrections

A workflow that combines a HITL gate, which waits for a professor's approval when an important academic change request such as a grade correction is received, with retry logic for campus network errors.

---

## 1. How It Works

- **Entry point**: `root_agent` in `agent.py`
- **Key features**:
  - `RequestInput`: takes the student's reason for the grade correction and the course name, then switches to the responsible professor's approval form (`adk_request_input`)
  - If the professor approves (`approve: True`), it moves to the node that updates the academic DB; if rejected, it explains the reason
  - If a transient connection error occurs while updating the DB, it automatically retries up to 3 times (Retry)

---

## 2. How to Run

🟢 **Runs offline immediately without an LLM key.**

```bash
cd part14_lab
uv run run_lab.py 5
```

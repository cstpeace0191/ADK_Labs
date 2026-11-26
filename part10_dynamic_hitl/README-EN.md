# part10_dynamic_hitl — Dynamic Workflows, HITL, and Retry (Dynamic, HITL & Retry)

> Pairs with the lecture notes **Part 10 · 10. Dynamic · HITL · Retry** (slides 106–114).

Covers **dynamic nodes/parallel processing**, where the shape of the graph is determined at runtime; **Human-in-the-Loop (HITL)**, which safely handles human intervention; and the **Retry** pattern, which recovers from transient failures.

---

## 1. Folder Structure and Workflow List

```text
part10_dynamic_hitl/
├── dynamic_workflow/    # Dynamically creates and runs nodes at runtime
├── dynamic_parallel/    # Dynamically runs a variable number of workers in parallel based on the input count (array)
├── hitl_workflow/       # Basic pattern of waiting for human input and pausing/resuming via RequestInput
├── feedback_workflow/   # Shows recommendations to a human and incorporates their feedback (preferences/edits)
├── approval_gate/       # Approval gate and audit log for high-risk operations (refund approval, etc.)
├── retry_workflow/      # Progressive retry policy for transient network failures
├── run_part10.py        # 🟢 Offline unified runner for all part10 workflows
└── README-EN.md            # This document
```

---

## 2. Core Mechanisms of HITL and Dynamic Patterns

| Workflow | Core mechanism | Description |
|---|---|---|
| **dynamic_workflow** | Runtime graph expansion | Dynamically connects and runs as many nodes as there are (non-fixed) work steps |
| **dynamic_parallel** | Dynamic fan-out | Uses the `gather` pattern to run N analysis workers concurrently for N input topics |
| **hitl_workflow** | `RequestInput` | Emits an `adk_request_input` event, pauses execution, and resumes after receiving external input |
| **feedback_workflow** | Interactive feedback | Presents a candidate payload to the user and finalizes the schedule based on the user's choices/comments |
| **approval_gate** | Administrator approval gate | Receives approval (`approve: True`) or rejection (`approve: False`) with a reason and keeps an audit trail |
| **retry_workflow** | Exception retry policy | On network errors in attempts 1 and 2, waits with backoff and then recovers automatically on attempt 3 |

---

## 3. How to Run

Run from the `part10_dynamic_hitl` folder:

```bash
cd part10_dynamic_hitl

# 1. Run all labs sequentially (🟢 runs offline immediately without an LLM API key)
uv run run_part10.py

# 2. Try the interactive HITL form directly in the web UI (http://localhost:8000)
adk web --port 8000
```

# approval_gate — High-Risk Approval Gate and Audit Workflow

An enterprise HITL pattern that requires approval from a responsible person before executing high-risk operations such as refunds, money transfers, or data deletion, and records every decision in an audit log.

---

## 1. How It Works

- **Entry point**: `root_agent` in `agent.py`
- **Execution flow**:
  1. Creates an approval request containing order number `ORD-777`, the payment amount (`450,000 won`), and a policy flag (`opened item`)
  2. Pauses at the approval gate (`RequestInput`)
  3. The administrator's response:
     - `{'approve': True, 'note': '단골 고객'}` ("regular customer") → executes the refund and writes an audit log entry
     - `{'approve': False, 'note': '정책 위반'}` ("policy violation") → rejects the refund and records the reason
  4. The decision time, approval status, and reason are permanently recorded in the session audit log (`audit_log`)

---

## 2. How to Run

🟢 **Runs without an LLM key.**

```bash
cd part10_dynamic_hitl
uv run run_part10.py
```

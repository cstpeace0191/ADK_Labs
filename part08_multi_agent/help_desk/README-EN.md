# help_desk — Customer Center Handoff Multi-Agent

A hierarchical help desk system that transfers control to the most suitable dedicated agent depending on the customer's inquiry.

---

## 1. How It Works

- **Entry point**: `root_agent` (`triage_agent`) in `agent.py`
- **Sub-agent list**:
  - `billing_agent`: looks up causes of payment failures, explains refund policies
  - `tech_agent`: technical support for app crashes, login errors, and network issues
- **How it works**:
  - As soon as the user asks `Why did the payment for INV-2026-001 fail?`, the receptionist (`triage_agent`) transfers the conversation to `billing_agent`.
  - From then on, `billing_agent` takes over payment-related conversation, and if the user mentions a technical problem, it is flexibly handed off again to `tech_agent`.

---

## 2. How to Run

Run from the `part08_multi_agent` folder:

```bash
cd part08_multi_agent
uv run run_multi_agent.py help_desk
```

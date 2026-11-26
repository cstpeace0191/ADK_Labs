# expense_workflow — Real-World Case ②: Business-Trip Expense Review Workflow

A workflow that analyzes corporate business-trip expense claims (receipt amounts, categories) and handles branching between automatic approval and department-head sign-off.

---

## 1. Business Flow

1. **Receipt review (`audit_receipt`)**: checks whether the supporting evidence is valid
2. **Internal delegation-of-authority branching (`check_limit`)**:
   - 200,000 won or less: automatic approval (Auto-Approved) and transfer to the accounting system
   - Over 200,000 won: requires a written justification and branches to department-head sign-off (Needs Review)
3. **Final settlement report generation**

---

## 2. How to Run

🟢 **Runs without an LLM key.**

```bash
cd part09_graph_workflow
uv run run_workflows.py expense
```

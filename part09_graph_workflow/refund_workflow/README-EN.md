# refund_workflow — Real-World Case ①: Order Refund Automation Workflow

A real-world workflow that combines order validation for an e-commerce service, refund API calls per payment method, and generation of customer-tailored notices.

---

## 1. Business Flow

1. **Order lookup (`fetch_order`)**: looks up payment status and amount by order number
2. **Policy validation (`check_policy`)**: determines whether it is within 30 days of purchase
3. **Amount branching (`route_by_amount`)**:
   - 100,000 won or less: automatic immediate refund
   - Over 100,000 won: registered in the manual administrator approval queue
4. **Result notification (`format_notice`)**: issues a friendly result notice to the user

---

## 2. How to Run

🟢 **Runs without an LLM key.**

```bash
cd part09_graph_workflow
uv run run_workflows.py refund
```

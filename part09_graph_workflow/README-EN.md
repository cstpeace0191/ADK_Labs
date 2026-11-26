# part09_graph_workflow — ADK 2.0 Graph Workflow

> Pairs with the lecture notes **Part 9 · 09. ADK 2.0 Graph Workflow** (slides 96–105).

Covers patterns that combine deterministic control flow based on a directed graph of nodes and edges with LLM agents.

---

## 1. Folder Structure and Workflow List

```text
part09_graph_workflow/
├── seq_workflow/        # Sequential execution pattern (START → step1 → step2 → ...)
├── route_workflow/      # Conditional branching pattern (route edge mapping)
├── fan_workflow/        # Parallel branching (Fan-Out) and aggregation (Fan-In / JoinNode)
├── loop_workflow/       # Repeat/retry loop via a back-edge
├── refund_workflow/     # Real-world case ①: automatic refund and exception review workflow
├── expense_workflow/    # Real-world case ②: automatic business-trip expense review and approval branching
├── run_workflows.py     # 🟢/🔑 Unified runner for all part09 workflows
└── README-EN.md            # This document
```

---

## 2. Basic Graph Patterns and Topologies

| Workflow | Structure (topology) | Description |
|---|---|---|
| **seq_workflow** | `START → a → b → END` | The previous node's output is passed serially as the next node's input |
| **route_workflow** | `START → router → {A: node_a, B: node_b}` | Dynamic branching based on the returned `Event(route="...")` |
| **fan_workflow** | `START → [worker1, worker2] → JoinNode` | Runs multiple tasks in parallel, then aggregates the results into a dictionary |
| **loop_workflow** | `node → check → {RETRY: node, DONE: END}` | A loop that returns to the previous node until the exit condition is met |
| **refund_workflow** | Validation → amount/reason routing → refund → LLM notice | A real-world e-commerce refund processing pipeline |
| **expense_workflow**| Amount check → auto-approval / manager review branch | A typical corporate expense approval automation system |

---

## 3. How to Run

Run from the `part09_graph_workflow` folder:

```bash
cd part09_graph_workflow

# 1. Run all workflows sequentially (everything except seq runs immediately 🟢 without an LLM key)
uv run run_workflows.py all

# 2. Run individual workflows
uv run run_workflows.py route
uv run run_workflows.py fan
uv run run_workflows.py loop
uv run run_workflows.py refund
uv run run_workflows.py expense
uv run run_workflows.py seq       # 🔑 Gemini key required

# 3. View the graph visualization in the web dev UI (Graph tab)
adk web --port 8000
```

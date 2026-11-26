# part08_multi_agent — Multi-Agent Systems

> Pairs with the lecture notes **Part 8 · 08. Building Multi-Agent Systems** (slides 90–95).

Covers the core architectural patterns in which multiple specialized agents collaborate: **Handoff (transfer)**, **ADK 1.x pipelines (sequential · parallel · loop)**, and the **ADK 2.0 Task delegation pattern**.

---

## 1. Folder Structure and Sub-Agents

```text
part08_multi_agent/
├── help_desk/           # Dynamic conversation transfer based on sub_agents (Triage → Billing / Tech)
├── report_pipeline/     # SequentialAgent + ParallelAgent + LoopAgent (report generation pipeline)
├── travel_planner/      # Collaboration of ADK 2.0 single_turn (weather) and task (flight booking) sub-agents
├── run_multi_agent.py   # 🔑 part08 unified runner script
└── README-EN.md            # This document
```

---

## 2. Comparison of Multi-Agent Patterns

| Subfolder | Core structure | How it works |
|---|---|---|
| **help_desk** | `sub_agents=[billing, tech]` | A receptionist classifies (triages) the conversation and hands off session control to a specialized sub-agent |
| **report_pipeline** | `Sequential`, `Parallel`, `Loop` | Combines 1.x container agents into a research → drafting → review loop pipeline |
| **travel_planner** | `single_turn=True`, `task` mode | The coordinating agent does a one-off weather lookup and delegates flights to an interactive dedicated Task agent |

---

## 3. How to Run

Run from the `part08_multi_agent` folder:

```bash
cd part08_multi_agent

# Run all multi-agent examples sequentially
uv run run_multi_agent.py all

# Run individual agents
uv run run_multi_agent.py help_desk
uv run run_multi_agent.py pipeline
uv run run_multi_agent.py travel

# Interactive run
adk run help_desk
adk web --port 8000
```

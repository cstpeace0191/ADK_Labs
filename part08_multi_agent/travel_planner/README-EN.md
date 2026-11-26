# travel_planner — ADK 2.0 Task Delegation Travel Planner

A lab in which a coordinating planner agent intelligently orchestrates by separating one-off lookups (`single_turn`) from interactive multi-step work (`task` sub-agents).

---

## 1. How It Works

- **Entry point**: `root_agent` (`planner`) in `agent.py`
- **Sub-agent structure**:
  - `weather_scout` (`single_turn=True`): checks only the weather for the Jeju Island travel dates in a one-off manner and returns to the parent immediately
  - `flight_agent` (Task mode): performs an independent conversational task that completes the flight booking by asking the user back for their preferred seat (window/aisle) and time slot (morning/afternoon)

---

## 2. How to Run

Run from the `part08_multi_agent` folder:

```bash
cd part08_multi_agent
uv run run_multi_agent.py travel
```

# analyst_agent — Analyst Agent Based on AgentTool

A pattern that wraps independent agents with Gemini's built-in features (`google_search`, `BuiltInCodeExecutor`) in `AgentTool`, so that a parent agent can call them like ordinary functions.

---

## 1. How It Works

- **Entry point**: `root_agent` (`analyst`) in `agent.py`
- **Diagram**:
  ```
                 [analyst (root_agent)]
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
  [AgentTool]        [AgentTool]       [Function Tools]
  searcher           calculator        list_products, add_to_cart
  (google_search)    (code executor)
  ```
- **Why AgentTool is needed**:
  - `google_search` and `BuiltInCodeExecutor` are Gemini-specific features and are tricky to mix with other ordinary custom tools in a single agent.
  - Each is separated into a dedicated sub-agent and wrapped with `AgentTool(agent=...)`, giving the parent agent a single tool interface.

---

## 2. How to Run

Run from the `part06_tools` folder:

```bash
cd part06_tools
uv run run_tools.py analyst
```

> ⚠ **Note**: The `google_search` feature may be blocked by the per-minute call limit (429) on a free API key. Code execution in the calculator (`calculator`) works normally.

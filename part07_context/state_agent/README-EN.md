# state_agent — State Management Agent Based on Prefix Scopes

An agent that verifies the effective scope of state according to the `user:`, `app:`, and `temp:` prefixes, and persistent state preservation through `DatabaseSessionService (SQLite)`.

---

## 1. How It Works

- **Entry point**: `root_agent` in `agent.py`
- **Tool integration**:
  - `set_name`: stores user information in the form `tool_context.state['user:name'] = name`
  - `record_visit`: updates the per-session visit count (`visits`) and temporary data (`temp:last_tool`)
- **Persistence verification**:
  - When the user's name is stored in session 1, it is committed to the SQLite DB (`sessions.db`).
  - When a new session 2 is created with the same `user_id`, `user:name` is preserved and used in the greeting, while the session-scoped variable `visits` starts again from 0.

---

## 2. How to Run

Run from the `part07_context` folder:

```bash
cd part07_context
uv run run_state_sessions.py
```

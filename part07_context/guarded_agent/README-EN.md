# guarded_agent — Callback Guardrail and Audit Logging Agent

An agent for practicing callbacks and plugins that intervene before/after LLM calls and before/after tool execution to enforce security policies.

---

## 1. How It Works

- **Entry point**: `root_agent` in `agent.py`
- **Implemented guardrails**:
  1. **`before_model_callback` (`guard`)**:
     - If the user input contains forbidden words such as "resident registration number" or "password", it returns a block message immediately without calling the LLM (🟢 zero tokens and API cost).
  2. **`before_tool_callback` (`check_args`)**:
     - When the `add_to_cart` tool is called with a quantity over 10, it returns an error without running the tool function.
  3. **`AuditPlugin`**:
     - Subclasses `BasePlugin` to record every LLM request prompt and model response in an audit log.

---

## 2. How to Run

Run from the `part07_context` folder:

```bash
cd part07_context
uv run run_callbacks.py
```

### Expected output example
```text
[user] Here is my resident registration number: 900101-1234567
  → Blocked: sensitive information cannot be processed. (LLM call blocked)

[user] Put 99 mice in my cart
  → Tool error: maximum 10 (tool function not executed)
```

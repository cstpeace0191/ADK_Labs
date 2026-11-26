# part07_context — Context, State, Memory, and Guardrails

> Pairs with the lecture notes **Part 7 · 07. Session · State · Memory · Callback** (slides 83–89).

Covers **State prefix scopes** for managing conversation state, **session persistence (SQLite DatabaseSessionService)**, **MemoryService** for long-term memory, and **Callbacks & Plugin guardrails** for security and monitoring.

---

## 1. Folder Structure and Sub-Agents

```text
part07_context/
├── state_agent/             # State scopes (user:, app:, session) and SQLite persistence
├── memory_agent/            # Recalling past sessions with InMemoryMemoryService
├── guarded_agent/           # Guardrails based on before_model and before_tool callbacks
├── audit_plugin.py          # BasePlugin implementation that intercepts every LLM request/response
├── run_state_sessions.py    # 🔑 Lab runner for persisting user state with SQLite
├── run_memory.py            # 🔑 Lab runner for storing and searching long-term memory
├── run_callbacks.py         # 🟢/🔑 Runner for callback guardrails and AuditPlugin behavior
└── README-EN.md                # This document
```

---

## 2. Key Concepts Summary

### ① State prefix scope rules
- `user:name`: user-level state (persists permanently, even in new sessions of the same user)
- `app:notice`: app-wide shared state (shared by all users)
- `temp:cached`: temporary in-memory state (not persisted to the session DB)
- `visits`: session-level state (disappears when that conversation session ends)

### ② Callback behavior rules
- `before_model_callback`: inspects the request right before the LLM call. Returning an `LlmResponse` skips the LLM call and returns that response immediately (sensitive-information blocking guardrail).
- `before_tool_callback`: validates arguments right before tool execution. Returning a `dict` skips running the actual tool function and injects that error result instead (quantity-limit guardrail).

---

## 3. How to Run

Run all commands from the `part07_context` folder:

```bash
cd part07_context

# 1. Test State scopes and SQLite session persistence (🔑 Gemini key required)
uv run run_state_sessions.py

# 2. Test storing and recalling long-term memory (🔑 Gemini key required)
uv run run_memory.py

# 3. Test callback guardrails and plugin logging (🟢 offline when blocked)
uv run run_callbacks.py
```

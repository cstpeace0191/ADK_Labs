# memory_agent — Long-Term Memory Recall Agent Based on MemoryService

A **Memory Service** lab agent that goes beyond the scope of a single session: it stores key facts shared across multiple past conversation sessions on a vector/semantic basis and recalls them when needed.

---

## 1. How It Works

- **Entry point**: `root_agent` in `agent.py`
- **Core components**:
  - `InMemoryMemoryService`: an in-memory store that manages memories extracted from agent conversations
  - `load_memory`: the Runner searches for past memories related to the user's query and pre-injects them into the agent's context
- **Lab scenario**:
  1. Session 1: "I have a peanut allergy" (stored in the memory service)
  2. Session 2: "Do you remember my allergy? Recommend a dinner menu" (a new session, but past memories are searched automatically and a peanut-free menu is recommended)

---

## 2. How to Run

Run from the `part07_context` folder:

```bash
cd part07_context
uv run run_memory.py
```

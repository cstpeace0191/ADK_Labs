# hitl_workflow — Basic Human-in-the-Loop (HITL) Workflow

A basic pattern that raises `RequestInput` at the point during workflow execution where human input is needed, temporarily suspends execution, and resumes after receiving the input.

---

## 1. How It Works

- **Entry point**: `root_agent` in `agent.py`
- **Suspend and resume mechanism**:
  1. During workflow execution, reaches the `RequestInput(prompt="숫자를 입력하세요:")` ("Enter a number:") node
  2. The ADK Runner emits an `adk_request_input` function_call event and temporarily pauses execution
  3. When a `FunctionResponse` is sent to the session with the same `interrupt_id` and `invocation_id`, execution resumes immediately from where it paused

---

## 2. How to Run

🟢 **Runs without an LLM key.**

```bash
cd part10_dynamic_hitl
uv run run_part10.py
```

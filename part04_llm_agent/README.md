# part04_llm_agent — Advanced LLM Agent Features

> Pairs with the lecture notes **Part 4 · 04. LLM Agent Programming** (slides 49–56).

Covers the core building blocks of Google ADK's `Agent`: **tool integration**, **prompt templates (State substitution)**, **structured output (`output_schema`)**, **model thinking configuration (`Planner`)**, and **integration with other providers' models (`LiteLLM`)**.

---

## 1. Folder Structure and Agent List

```text
part04_llm_agent/
├── weather_agent/     # Tool calls and session State integration
├── tutor_agent/       # Session variable substitution in prompt templates ({user:name}, {course})
├── reviewer_agent/    # Pydantic-based structured output enforcement and saving to state['review']
├── planner_agent/     # BuiltInPlanner (exposing the thinking process) and PlanReActPlanner
├── litellm_agent/     # Integration with other model providers (Anthropic Claude, etc.) via LiteLLM
├── run_with_runner.py # 🔑 Unified runner script
├── tutor_state.json   # Initial State for running tutor_agent with adk run / adk web
└── README.md          # This document
```

---

## 2. Key Concepts per Agent

| Agent | Core ADK feature | Highlights |
|---|---|---|
| **weather_agent** | Plain function tool integration | Automatic schema conversion from function signatures and docstrings |
| **tutor_agent** | State template substitution | Injects session state variables into the instruction in the form `{user:name}` |
| **reviewer_agent** | `output_schema`, `output_key` | Enforces response JSON with a Pydantic model and automatically saves it to `state['review']` |
| **planner_agent** | `BuiltInPlanner`, `PlanReActPlanner` | Gemini Thinking configuration (`include_thoughts=True`) |
| **litellm_agent** | `LiteLlm` adapter | Swaps in and runs heterogeneous LLMs such as Claude besides Gemini |

---

## 3. How to Run

### ① Unified runner (🔑 Gemini key required)
Run `run_with_runner.py` from the `part04_llm_agent` folder:

```bash
cd part04_llm_agent

# Run all agents sequentially
uv run run_with_runner.py all

# Run a specific agent individually
uv run run_with_runner.py weather
uv run run_with_runner.py tutor
uv run run_with_runner.py reviewer
uv run run_with_runner.py planner
uv run run_with_runner.py litellm
```

### ② Interactive interfaces (`adk web` / `adk run`)
```bash
# Run a REPL for a chosen agent
adk run weather_agent
adk run reviewer_agent

# Select and run agents in the web UI (http://localhost:8000)
adk web --port 8000
```

> ⚠ Run these with the project virtual environment (`..\.venv\Scripts\Activate.ps1` or `uv run ...`). Agent folders are packages, not scripts, so `python .\tutor_agent\` does not work.

### ③ Running tutor_agent (initial State required)

The instruction of `tutor_agent` contains two State templates:

| Template | Meaning | If missing |
|---|---|---|
| `{course}` | Course name in session State | **Error** — `Context variable not found: `course` in agent 'tutor'.` |
| `{user:name?}` | Student name (user scope) | `?` makes it optional → replaced with an empty string |

So `adk run tutor_agent` on its own fails before the LLM is even called. You must create the session **with an initial State**. The sample State is in [tutor_state.json](tutor_state.json):

```json
{ "course": "Agentic AI", "user:name": "Kim Chulsoo" }
```

**(a) Unified runner** — injects the State with `create_session(state=...)`:
```bash
uv run run_with_runner.py tutor
```

**(b) `adk run --state` — bash / zsh** (`adk run` has no `--state_file` option; only `--state`, which takes a JSON string):
```bash
# Interactive REPL
adk run --state '{"course": "Agentic AI", "user:name": "Kim Chulsoo"}' tutor_agent

# One question only
adk run --state "$(cat tutor_state.json)" tutor_agent "What is a Runner?"
```

**(c) `adk run --state` — Windows PowerShell 5.1** — PowerShell strips the inner double quotes when it passes arguments to an external program, so escape them as `\"`:
```powershell
# Inline JSON
adk run --state '{\"course\": \"Agentic AI\", \"user:name\": \"Kim Chulsoo\"}' tutor_agent

# Pass the contents of tutor_state.json
adk run --state ((Get-Content tutor_state.json -Raw) -replace '"','\"') tutor_agent
```

**(d) `adk web`** — the "New Session" button creates an empty State, so create the session through the API first, then pick it in the UI:
```powershell
adk web --port 8000      # terminal 1

# terminal 2 (PowerShell): create session s1 with the initial State (the web UI's default user_id is "user")
Invoke-RestMethod -Method Post -ContentType "application/json" `
  -Uri http://localhost:8000/apps/tutor_agent/users/user/sessions `
  -Body (@{ session_id = "s1"; state = (Get-Content tutor_state.json -Raw | ConvertFrom-Json) } | ConvertTo-Json)
```
```bash
# terminal 2 (bash/curl)
curl -X POST http://localhost:8000/apps/tutor_agent/users/user/sessions \
  -H "Content-Type: application/json" \
  -d '{"session_id": "s1", "state": {"course": "Agentic AI", "user:name": "Kim Chulsoo"}}'
```
In the browser, select `tutor_agent` → open session `s1` from the Sessions list → start chatting. The State tab shows `course` and `user:name`.

**Things to try**
- Remove `user:name` from the State → the tutor no longer calls you by name (`{user:name?}` becomes empty).
- Remove `course` → you get the `Context variable not found` error (a required template).
- Change `course` (e.g. `"Data Structures"`) → the same question is answered from that course's point of view.

### ④ What happens inside `adk run --state ... tutor_agent`

```bash
adk run --state '{"course": "Agentic AI", "user:name": "Kim Chulsoo"}' tutor_agent
```

**1. The CLI reads the State** — it parses the `--state` JSON string into a dict:
```python
{"course": "Agentic AI", "user:name": "Kim Chulsoo"}
```

**2. It loads the agent and creates a session**
- It loads `root_agent` from `tutor_agent/agent.py`.
- It creates a new session with `session_service.create_session(app_name="tutor_agent", user_id="user", state={...})`.
- The session service stores each key in a scope chosen by its prefix:

| Key | Scope | Meaning |
|---|---|---|
| `course` | Session scope | Used only in this session |
| `user:name` | User scope | Shared by every session of the same `user_id` |

- When the session is read back, both scopes are merged, so `session.state` shows both keys.
- By default (`--use_local_storage`), they are saved in a local DB under `tutor_agent/.adk/`.

**3. On each question, the instruction is filled in** — before calling the LLM, ADK's instruction step (`inject_session_state`) replaces the templates:

| Template | Key looked up | Result |
|---|---|---|
| `{course}` | `state["course"]` | `Agentic AI` |
| `{user:name?}` | `state["user:name"]` | `Kim Chulsoo` (the `?` makes it optional, so a missing value becomes an empty string) |

**4. The system instruction the LLM actually receives**
```text
You are the teaching assistant for the Agentic AI course.
Student name: Kim Chulsoo
1) First, restate the question in one sentence.
2) Answer in the order: concept → example → check question.
3) If you don't know, say you don't know.
If a student name is given, address the student by name politely.
```
So the answer opens by addressing "Kim Chulsoo", then restates the question and goes concept → example → check question.

**Notes**
- **The values are filled in again on every turn.** If a tool or callback changes the State during the conversation, the next turn's instruction reflects it.
- **Each run creates a new session.** But `user:name` is user-scoped, so while local storage is used it stays available to other sessions of the same `user_id`.
- **Why PowerShell 5.1 strips the quotes:** PowerShell 5.1 does not escape the `"` inside a string when it passes arguments to an external program (`adk.exe`). Written as plain `'{"course": "Agentic AI"}'`, the program receives a broken string such as `{course: Agentic` and JSON parsing fails. Escape the quotes as `\"`, as in (c), or use the stop-parsing token `--%`:
  ```powershell
  adk run --% --state "{\"course\": \"Agentic AI\", \"user:name\": \"Kim Chulsoo\"}" tutor_agent
  ```

---

## 4. Planners: `BuiltInPlanner` vs `PlanReActPlanner`

A Planner in ADK is **not a planning engine**. It is a small hook that changes *how the model is asked to think* before each LLM call (`build_planning_instruction` / `apply_thinking_config`), and *how the reply is post-processed* afterwards (`process_planning_response`). You attach one with `Agent(planner=...)` (see [planner_agent/agent.py](planner_agent/agent.py)).

### 4-1. `BuiltInPlanner` — uses the model's native thinking

```python
from google.adk.planners import BuiltInPlanner
from google.genai import types

thinking_agent = Agent(
    name="thinker",
    model="gemini-3.8-flash",
    instruction="Think step by step, then answer concisely with only the conclusion.",
    planner=BuiltInPlanner(
        thinking_config=types.ThinkingConfig(
            include_thoughts=True,   # return thought summaries as parts with thought=True
            thinking_level="low",    # minimal | low | medium | high
        )),
)
```

- **What it does:** before each model call, it puts `thinking_config` into `llm_request.config.thinking_config`. If `generate_content_config` already has a `thinking_config`, the planner's value overwrites it (with a warning).
- **What it does not do:** it adds no system instruction (`build_planning_instruction` returns `None`) and does not touch the response (`process_planning_response` returns `None`). The reasoning happens **inside the model**.
- **Key settings:**
  - `thinking_level` (`minimal`/`low`/`medium`/`high`) or `thinking_budget` (number of tokens) — use **only one of them**, not both.
  - `include_thoughts=True` — the model returns thought summaries as `Part(thought=True)`. They show up in the event stream and the adk web UI, but are not part of the final answer text.
- **Requirement:** the model must support thinking (e.g. Gemini 2.5+ / 3.x). Thinking tokens are billed and add latency, so raise the level only when the task needs it.

### 4-2. `PlanReActPlanner` — ReAct-style planning through the prompt

```python
from google.adk.planners import PlanReActPlanner

react_agent = Agent(name="reactor", model=MODEL,
                    instruction="Make a plan, then answer.",
                    planner=PlanReActPlanner())
```

- **What it does:** it appends a long system instruction telling the model to (1) write a plan, (2) interleave tool calls with reasoning, and (3) return one final answer, using these tags:
  `/*PLANNING*/` → `/*ACTION*/` · `/*REASONING*/` → (`/*REPLANNING*/` if the plan fails) → `/*FINAL_ANSWER*/`
- **Response post-processing:** text before `/*FINAL_ANSWER*/`, and text that starts with a planning tag, is stripped of its tags and marked `thought=True`. Only the text after `/*FINAL_ANSWER*/` stays as the visible answer. If the reply contains function calls, it keeps the parts up to the first group of calls and drops the text after them.
- **Requirement:** none. It is plain prompting, so it also works with models **without native thinking** (e.g. other providers through LiteLLM). The trade-off is that it depends on the model following the tag format.

### 4-3. Comparison

| | `BuiltInPlanner` | `PlanReActPlanner` (ReAct-based) |
|---|---|---|
| Mechanism | Model API feature (`ThinkingConfig`) | Prompt engineering (system instruction + tags) |
| Where reasoning happens | Inside the model (hidden thinking tokens) | In the output text, as tagged sections |
| Changes to the prompt | None | Adds a long planning instruction |
| Response post-processing | None (the model marks thoughts itself) | Splits tags, marks reasoning as `thought=True`, keeps the `FINAL_ANSWER` part |
| Model requirement | A thinking-capable model (Gemini 2.5+/3.x) | Any model that follows instructions well |
| Control knobs | `thinking_level` or `thinking_budget`, `include_thoughts` | None (fixed prompt) |
| Plan visibility | Thought summaries only (if `include_thoughts=True`) | Full plan / reasoning / replanning text |
| Cost | Thinking tokens (billed as output) | Longer prompt + longer output text |
| Reliability | High: no format to break | Depends on the model obeying the tag format |
| When to use | Default choice for Gemini | Models without native thinking, or when you want to show an explicit plan → act → replan trace for teaching/debugging |

**Rule of thumb:** with Gemini, use `BuiltInPlanner` and tune `thinking_level`. Use `PlanReActPlanner` when the model has no built-in thinking, or when you want the plan and the ReAct loop written out explicitly. In both cases the agent's tool-call loop is still run by ADK itself; the planner only shapes how the model reasons within that loop.

Try both with `uv run run_with_runner.py planner` (17 × 23 → `thinker`, weekend trip plan → `reactor`). In `adk web`, switch the exported agent with `root_agent = ...` at the bottom of [planner_agent/agent.py](planner_agent/agent.py).

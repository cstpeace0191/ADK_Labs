# appendixA_python_for_adk — Appendix A. Python for ADK Labs

> Pairs with **Appendix A (slides 163–198)** of the lecture notes `10-12주차강의노트(Google ADK Agent Programming)_20261111f.pptx`.
> You **run and verify for yourself** the Python techniques needed to read and extend ADK code (async/await, the event loop, concurrency control, generators,
> async with, type hints · Pydantic, inheritance · callbacks · decorators).

**Every script runs 🟢 without an LLM** (no Gemini key required). Labs that involve ADK run the Runner's real code in two ways.

- **Custom agent** (subclassing `BaseAgent`): an agent that produces token chunks and events itself (A3 · A6 · A7)
- **Scripted model** (`_helpers.scripted_model`): `before_model_callback` returns a predetermined response.
  Using the principle from the Appendix A6 callback slide (returning a value skips the model call),
  the function_call → tool execution → function_response → re-call loop runs exactly as-is without an LLM (A5 · A6 · A7)

## Running

From the `ADK_Labs/appendixA_python_for_adk` folder:

```bash
uv run run_all.py --quiet          # Run all 7 scripts and show only the summary
uv run a1_async_basics.py order    # Run a single item (runs all if no item is given)
```

If you have activated the virtual environment, you can use `python` instead of `uv run`.

## Slide ↔ Lab Map

| Appendix (slide) | Script · item | What to check |
|---|---|---|
| **A1** Sync vs async (165) · async/await (168) | `a1_async_basics.py sync` | Sync 0.9s vs async 0.3s — the waits overlap |
| A1 await (169) | `a1_async_basics.py await` | While `handle()` waits for a response, other coroutines run |
| A1 When does await suspend? (170) | `a1_async_basics.py suspend` | `quick → quick → other runs → after sleep(0)` — a coroutine that finishes immediately does not yield |
| A1 How await works (171) | `a1_async_basics.py bytecode` | `GET_AWAITABLE → SEND → YIELD_VALUE → RESUME → … → STORE_FAST` |
| A1 Event loop (172–174) | `a1_async_basics.py loop` | `_ready` (call_soon · create_task) · `_scheduled` (call_later) queues |
| A1 Scheduling experiment (175) | `a1_async_basics.py order` | Same order as the slide's table: call_soon → A·B·C start → C ends → B ends → call_later → A ends |
| A1 Core asyncio objects (176) | `a1_async_basics.py objects` | `never awaited` warning · a Task is a Future · TaskGroup cancels the rest on failure |
| A1 How asyncio.run works (178) | `a1_async_basics.py run` | `asyncio.run()` inside a running loop → RuntimeError; remaining Tasks are cancelled when main ends |
| **A2** Lock · Semaphore · Event (179) | `a2_concurrency.py lock` · `semaphore` · `event` | Without a Lock, adding 100 times yields 1 · at most 3 run concurrently · "wait until saved" handshake |
| A2 gather vs TaskGroup (180) | `a2_concurrency.py gather` · `taskgroup` | gather must be cancelled manually to clean up · TaskGroup cancels automatically + `except*` |
| A2 Timeouts · contextvars (181) | `a2_concurrency.py timeout` · `contextvars` | TimeoutError outside the block · a different request_id per Task |
| **A3** iterator · generator · yield (182–184) | `a3_generators.py iter` · `yield` · `agen` | StopIteration · suspends at yield and resumes · an async generator emits as soon as a value is produced |
| A3 Async generators and streaming (185) | `a3_generators.py stream` | Partial chunks are appended to the screen one at a time, and **only the final response is saved to the session** |
| **A4** async for · async with (186) | `a4_context_managers.py aiter` · `awith` · `runner` | `__aexit__` runs even on exceptions · when `async with Runner(...)` ends, toolsets · plugins are closed |
| A4 contextlib (187) | `a4_context_managers.py acm` · `aclosing` | Without aclosing, the finally after break runs late |
| **A5** Type hints = tool schema (188, main text 77) | `a5_types_pydantic.py schema` | Actual declaration JSON: `unit`, which has a default, is dropped from required |
| A5 Pydantic tool input (189) | `a5_types_pydantic.py pydantic` · `validate` | `minimum: 1` in `$defs.Order` · dict → Order conversion · handling invalid arguments (see "Version Differences" below) |
| A5 Advanced typing (190) | `a5_types_pydantic.py typing` | Resolving the `BeforeModelCallback` type alias |
| **A6** An Agent is a Pydantic model (191) | `a6_extend_adk.py model` | Name with spaces · typo argument `instructon` · name `user` → ValidationError, `clone()` |
| A6 Custom agent (192) | `a6_extend_adk.py custom` | Runs writer/critic and stops when state becomes `approved` |
| A6 Callbacks (193, main text 88–89) | `a6_extend_adk.py callback` | Plugin → sync → async order; stops at the first callback that returns a value |
| A6 Decorators · inspect (194, main text 77) | `a6_extend_adk.py decorator` | Without wraps, the name becomes `wrapper` and the description · arguments disappear · ToolContext injection |
| **A7** The actual run_async execution body (196, main text 25) | `a7_runner.py run_async` | The next event is produced only after the caller finishes processing |
| A7 run() yields one at a time (197, main text 26) | `a7_runner.py run` | The background produces ahead; the caller receives the first event immediately and takes the rest from the queue |
| Parallel tool calls (main text 78 · appendix 180) | `a7_runner.py parallel` | Two tools in one response start at the same time and finish together |

## Folder Structure

```text
appendixA_python_for_adk/
├── _path.py               # Adds the lab root to the import path and loads .env (same approach as other Parts)
├── _helpers.py            # section · Clock · scripted_model (scripted model) · run_turn (one Runner turn)
├── a1_async_basics.py     # A1 Async · asyncio (165–178)
├── a2_concurrency.py      # A2 Concurrency control (179–181)
├── a3_generators.py       # A3 Generators · streaming (182–185)
├── a4_context_managers.py # A4 async for · async with (186–187)
├── a5_types_pydantic.py   # A5 Type hints · Pydantic (188–190)
├── a6_extend_adk.py       # A6 Object model · extension (191–194)
├── a7_runner.py           # A7 ADK Runner (195–197)
└── run_all.py             # Run everything · summary
```

## Version Differences (appendix slides use google-adk 2.6.3, this lab venv uses 2.14.0)

The Appendix A explanations were verified against the google-adk 2.6.3 source, and this lab was run and verified on **google-adk 2.14.0 · Python 3.12** in `ADK_Labs/.venv`.
The slide content still holds in 2.14.0, with the following additions or changes.

| Item | 2.6.3 (slides) | 2.14.0 (lab results) |
|---|---|---|
| Pydantic argument conversion failure (189) | Logs only a warning and passes the original dict to the function | Default behavior is the same. If you enable the experimental feature `FUNCTION_TOOL_ARG_VALIDATION` (`ADK_ENABLE_FUNCTION_TOOL_ARG_VALIDATION=1`), the function is not executed and the error is returned to the LLM (`a5 validate` ②) |
| Callback first-argument type (190) | `CallbackContext` | `Context` (used the same way) |
| `Runner.run()` (197) | Queue + background thread + `asyncio.run()` | Same structure, plus it re-raises background exceptions to the caller and cancels execution if the caller stops midway |
| `await` bytecode (171) | Based on Python 3.11 | Python 3.12 additionally shows `END_SEND` etc. (`a1 bytecode`) |

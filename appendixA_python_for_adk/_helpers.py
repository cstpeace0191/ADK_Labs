"""Shared helpers for the Appendix A labs (all run without an LLM).

- section(): prints a lab step title
- Clock: prints with the time elapsed since the start of the run
- scripted_model(): builds a 'model that answers from a script' with before_model_callback.
  Without calling an LLM, you can run the Runner's real tool-call loop (function_call → tool execution →
  function_response → model called again) as-is. (the principle from the Appendix A6 callback slide)
- run_turn(): runs one turn with the Runner and prints a summary of the events
"""
from __future__ import annotations

import json
import time
from typing import Any, Callable

from google.adk.models import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types


def section(title: str) -> None:
    print(f"\n=== {title} ===")


class Clock:
    def __init__(self) -> None:
        self.t0 = time.perf_counter()

    def __call__(self, msg: str) -> None:
        print(f"  {time.perf_counter() - self.t0:5.2f}s  {msg}")


def _text(t: str) -> LlmResponse:
    return LlmResponse(content=types.Content(role="model", parts=[types.Part(text=t)]))


def _calls(calls: list[tuple[str, dict]]) -> LlmResponse:
    parts = [types.Part(function_call=types.FunctionCall(name=n, args=a)) for n, a in calls]
    return LlmResponse(content=types.Content(role="model", parts=parts))


def scripted_model(script: list[Any]) -> Callable:
    """Builds a before_model_callback that returns responses in the order of model calls.

    script items: str → text response, (name, args) → one tool call,
                [(name, args), ...] → multiple tool calls in one response (parallel calls)
    """
    steps = list(script)

    def before_model(callback_context, llm_request):
        if not steps:
            return _text("(end of script)")
        step = steps.pop(0)
        if isinstance(step, str):
            return _text(step)
        if isinstance(step, tuple):
            return _calls([step])
        return _calls(step)

    return before_model


async def run_turn(agent, text: str, *, app_name: str = "appendix_a", state: dict | None = None,
                   show: bool = True, runner: Runner | None = None, session_service=None):
    """Runs one turn. Returns (final text, list of events, session)."""
    ss = session_service or InMemorySessionService()
    runner = runner or Runner(agent=agent, app_name=app_name, session_service=ss)
    ss = runner.session_service
    session = await ss.create_session(app_name=app_name, user_id="u1", state=state or {})
    msg = types.Content(role="user", parts=[types.Part(text=text)])
    events, final = [], None
    if show:
        print(f"  [user] {text}")
    async for ev in runner.run_async(user_id="u1", session_id=session.id, new_message=msg):
        events.append(ev)
        if not show or not (ev.content and ev.content.parts):
            continue
        for p in ev.content.parts:
            if p.function_call:
                print(f"  [{ev.author}] function_call {p.function_call.name}({json.dumps(p.function_call.args, ensure_ascii=False)})")
            elif p.function_response:
                print(f"  [{ev.author}] function_response {p.function_response.name} -> {p.function_response.response}")
            elif p.text:
                print(f"  [{ev.author}] {p.text.strip()}")
                if ev.is_final_response():
                    final = p.text
    session = await ss.get_session(app_name=app_name, user_id="u1", session_id=session.id)
    return final, events, session

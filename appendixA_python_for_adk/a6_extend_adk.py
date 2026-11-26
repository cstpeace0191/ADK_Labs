"""Appendix A6 Object model · extension (Lecture Notes _20261111f slides 191–194) — runs without an LLM.

Run: python a6_extend_adk.py [model|custom|callback|decorator|all]
  model     : Agent is a Pydantic model — naming rules · typo arguments (extra="forbid") · clone() (191, main text 51)
  custom    : custom flow by subclassing BaseAgent + _run_async_impl (async generator) (192)
  callback  : functions as values — lists of sync · async callbacks, plugins first, stops at the first value (193, main text 88–89)
  decorator : tool schema with and without functools.wraps, ToolContext injection (194, main text 77)
"""
import asyncio
import functools
import json
import sys
import time
from typing import AsyncGenerator

import _path  # noqa: F401
from _helpers import run_turn, scripted_model, section
from common.config import MODEL
from google.adk.agents import BaseAgent, LlmAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event, EventActions
from google.adk.models import LlmResponse
from google.adk.plugins.base_plugin import BasePlugin
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools import FunctionTool, ToolContext
from google.genai import types
from pydantic import ValidationError
from typing_extensions import override


def say(author: str, ctx: InvocationContext, text: str, state: dict | None = None) -> Event:
    return Event(author=author, invocation_id=ctx.invocation_id,
                 content=types.Content(role="model", parts=[types.Part(text=text)]),
                 actions=EventActions(state_delta=state or {}))


# ---------------------------------------------------------------- model (191)
def demo_model() -> None:
    section("model: Agent is a Pydantic model (slide 191)")
    for kwargs in ({"name": "my agent"}, {"name": "helper", "instructon": "hi"}, {"name": "user"}):
        try:
            LlmAgent(model=MODEL, **kwargs)
            print(f"  LlmAgent({kwargs}) → created")
        except ValidationError as e:
            err = e.errors()[0]
            print(f"  LlmAgent({kwargs}) → ValidationError: {err['loc']} {err['msg']}")
    base = LlmAgent(name="helper", model=MODEL, instruction="Answer kindly")
    copy = base.clone(update={"name": "helper2"})
    print(f"  clone(update=...) → {copy.name} (instruction kept: {copy.instruction!r})")


# ---------------------------------------------------------------- custom (192)
class Writer(BaseAgent):
    @override
    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        n = ctx.session.state.get("round", 0) + 1
        yield say(self.name, ctx, f"draft v{n}", {"round": n})


class Critic(BaseAgent):
    @override
    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        ok = ctx.session.state.get("round", 0) >= 2
        yield say(self.name, ctx, "approved" if ok else "needs revision", {"approved": ok})


class ReviewLoop(BaseAgent):
    max_rounds: int = 3

    @override
    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        for _ in range(self.max_rounds):
            for agent in self.sub_agents:
                async for event in agent.run_async(ctx):
                    yield event
            if ctx.session.state.get("approved"):
                return


async def demo_custom() -> None:
    section("custom: subclass BaseAgent + _run_async_impl (slide 192)")
    loop = ReviewLoop(name="review_loop", sub_agents=[Writer(name="writer"), Critic(name="critic")])
    _, _, session = await run_turn(loop, "Write a report")
    print(f"  final state: {dict(session.state)}")
    print("  → receives sub-agent events with async for and yields them as-is; stops looping based on state")


# ---------------------------------------------------------------- callback (193)
calls: list[str] = []
CACHE = {"Seoul weather": "cache: sunny, 21°C"}


class LogPlugin(BasePlugin):
    async def before_model_callback(self, *, callback_context, llm_request):
        calls.append("plugin")
        return None


def log_call(callback_context, llm_request):  # sync callback
    calls.append("log_call")
    return None  # proceed as is


async def load_cache(callback_context, llm_request):  # async callback
    calls.append("load_cache")
    await asyncio.sleep(0.01)  # cache lookup I/O
    question = llm_request.contents[-1].parts[0].text
    hit = CACHE.get(question)
    return LlmResponse(content=types.Content(role="model", parts=[types.Part(text=hit)])) if hit else None


def stand_in_model(callback_context, llm_request):  # stands in for the LLM (lab only)
    calls.append("stand_in_model")
    return LlmResponse(content=types.Content(role="model", parts=[types.Part(text="(the model would have answered here)")]))


async def demo_callback() -> None:
    section("callback: passing functions as values to plug in behavior (slide 193)")
    agent = LlmAgent(name="assistant", model=MODEL,
                     before_model_callback=[log_call, load_cache, stand_in_model])
    runner = Runner(agent=agent, app_name="cb", session_service=InMemorySessionService(),
                    plugins=[LogPlugin(name="log_plugin")])
    for q in ("Seoul weather", "Busan weather"):
        calls.clear()
        await run_turn(agent, q, runner=runner, app_name="cb")
        print(f"    call order: {' → '.join(calls)}")
    print("  → plugins first, lists from the front, stops at the first callback that returns a value (sync · async can be mixed)")


# ---------------------------------------------------------------- decorator (194)
def timed_ok(func):
    @functools.wraps(func)  # preserves name · docstring · signature
    async def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return await func(*args, **kwargs)
        finally:
            print(f"    [timed] {func.__name__}: {time.perf_counter() - start:.3f}s")
    return wrapper


def timed_bad(func):  # no wraps
    async def wrapper(*args, **kwargs):
        return await func(*args, **kwargs)
    return wrapper


async def get_weather(city: str) -> dict:
    """Looks up the weather of a city."""
    await asyncio.sleep(0.02)
    return {"status": "success", "city": city, "temp": 21}


def save_note(text: str, tool_context: ToolContext) -> dict:
    """Saves a note to the session state."""
    tool_context.state["note"] = text
    return {"status": "success"}


def brief(func) -> str:
    d = FunctionTool(func)._get_declaration().model_dump(exclude_none=True)  # noqa: SLF001
    props = (d.get("parameters_json_schema") or {}).get("properties")
    return f"name={d.get('name')!r} description={d.get('description')!r} params={list(props) if props else None}"


async def demo_decorator() -> None:
    section("decorator: wrapping and inspecting functions (slide 194)")
    print(f"  with wraps   : {brief(timed_ok(get_weather))}")
    print(f"  without wraps: {brief(timed_bad(get_weather))}")
    print(f"  ToolContext arg: {brief(save_note)}  ← tool_context is not visible to the LLM")
    agent = LlmAgent(name="assistant", model=MODEL, tools=[timed_ok(get_weather), save_note],
                     before_model_callback=scripted_model([
                         ("get_weather", {"city": "Seoul"}),
                         ("save_note", {"text": "Seoul 21°C"}),
                         "Saved the note as well."]))
    _, _, session = await run_turn(agent, "Check the weather in Seoul and make a note")
    print(f"  session state: {json.dumps(dict(session.state), ensure_ascii=False)}  ← saved via the tool_context ADK injected")


DEMOS = {"model": demo_model, "custom": demo_custom, "callback": demo_callback, "decorator": demo_decorator}


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    names = list(DEMOS) if which == "all" else [which]
    for n in names:
        if n not in DEMOS:
            sys.exit(f"Unknown item: {n} (available: {', '.join(DEMOS)}, all)")
        r = DEMOS[n]()
        if asyncio.iscoroutine(r):
            asyncio.run(r)


if __name__ == "__main__":
    main()

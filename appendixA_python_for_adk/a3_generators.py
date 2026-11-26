"""Appendix A3 Generators · streaming (Lecture Notes _20261111f slides 182–185) — runs without an LLM.

Run: python a3_generators.py [iter|yield|agen|stream|all]
  iter   : the iterator protocol — a hand-written class vs. a generator function (182)
  yield  : the flow that pauses and resumes on every next() (183)
  agen   : generator · coroutine · async generator compared (184)
  stream : ADK streaming — partial events are yielded right away but are not saved to the session (185)
           (actually runs the Runner with a custom agent that emits token chunks instead of an LLM)
"""
import asyncio
import sys
from typing import AsyncGenerator

import _path  # noqa: F401
from _helpers import Clock, section
from google.adk.agents import BaseAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types


# ---------------------------------------------------------------- iter (182)
class Countdown:
    def __init__(self, n):
        self.n = n

    def __iter__(self):
        return self

    def __next__(self):
        if self.n == 0:
            raise StopIteration
        self.n -= 1
        return self.n + 1


def countdown(n):
    while n > 0:
        yield n  # emit a value and pause
        n -= 1


def demo_iter() -> None:
    section("iter: the contract a for loop knows = iter() + next() + StopIteration (slide 182)")
    print("  class iterator     :", list(Countdown(3)))
    print("  generator function :", list(countdown(3)))
    it = iter(countdown(2))
    print("  next(it) →", next(it), "/ next(it) →", next(it))
    try:
        next(it)
    except StopIteration:
        print("  next(it) → StopIteration (this is where a for loop ends)")


# ---------------------------------------------------------------- yield (183)
def traced(n):
    print("    [gen] body starts")
    while n > 0:
        print(f"    [gen] just before yield {n} — pauses here")
        yield n
        print(f"    [gen] resumed (local variable n={n} unchanged)")
        n -= 1
    print("    [gen] function ends → StopIteration")


def demo_yield() -> None:
    section("yield: pausing a function and resuming it (slide 183)")
    gen = traced(2)
    print("  gen = traced(2) → body has not run yet:", type(gen).__name__)
    for x in gen:
        print(f"  [caller] received {x}, processing")


# ---------------------------------------------------------------- agen (184)
async def coro_one():
    await asyncio.sleep(0.01)
    return "x"


async def agen_many(n):
    for i in range(n):
        await asyncio.sleep(0.05)  # while waiting
        yield f"chunk{i + 1}"  # emits several times


async def demo_agen() -> None:
    section("agen: four kinds of 'functions that can pause' (slide 184)")
    print("  regular function :", (lambda: "x")())
    print("  generator      :", list(countdown(2)))
    print("  coroutine        :", await coro_one())
    log = Clock()
    async for piece in agen_many(3):
        log(f"async generator: {piece} — received as soon as it is produced")


# ---------------------------------------------------------------- stream (185)
class FakeStreamingModel(BaseAgent):
    """An agent that emits token chunks (partial) one by one instead of an LLM, then a complete response at the end."""

    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        tokens = ["Seoul is ", "sunny ", "and the temperature ", "is 21°C."]
        for tok in tokens:
            await asyncio.sleep(0.08)  # time for a token to be generated
            yield Event(author=self.name, invocation_id=ctx.invocation_id, partial=True,
                        content=types.Content(role="model", parts=[types.Part(text=tok)]))
        yield Event(author=self.name, invocation_id=ctx.invocation_id,
                    content=types.Content(role="model", parts=[types.Part(text="".join(tokens))]))


async def demo_stream() -> None:
    section("stream: partial events and is_final_response() (slide 185)")
    agent = FakeStreamingModel(name="weather_streamer")
    ss = InMemorySessionService()
    runner = Runner(agent=agent, app_name="stream", session_service=ss)
    session = await ss.create_session(app_name="stream", user_id="u1")
    msg = types.Content(role="user", parts=[types.Part(text="Weather in Seoul?")])
    log = None  # time base of the first event (excluding the import delay of the first run)
    screen = ""
    async for event in runner.run_async(user_id="u1", session_id=session.id, new_message=msg):
        log = log or Clock()
        if event.partial:  # token chunk → append to the screen
            screen += event.content.parts[0].text
            log(f"partial  → screen: {screen}")
        elif event.is_final_response():  # complete answer
            log(f"final response → {event.content.parts[0].text}")
    session = await ss.get_session(app_name="stream", user_id="u1", session_id=session.id)
    kinds = ["user" if e.author == "user" else ("partial" if e.partial else "final") for e in session.events]
    print(f"  events saved to the session: {kinds}  → partial chunks are not saved")
    print("  (with Gemini, such partial events appear when you pass RunConfig(streaming_mode=StreamingMode.SSE))")


DEMOS = {"iter": demo_iter, "yield": demo_yield, "agen": demo_agen, "stream": demo_stream}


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

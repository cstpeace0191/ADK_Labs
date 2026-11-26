"""Appendix A7 ADK Runner (Lecture Notes _20261111f slides 195–197, main text 24–26) — runs without an LLM.

Run: python a7_runner.py [run_async|run|parallel|all]
  run_async : receive with async for — the agent proceeds only when the caller asks for the next one (196)
  run       : receive with a sync for — a background thread runs ahead and events pile up in a queue (197)
  parallel  : the model requests 2 tools at once → ADK runs them concurrently (main text 78 · appendix 180)

run_async · run use a custom agent that emits 3 events; parallel uses a 'model that answers from a script'
to run the Runner's real code. Gemini is not called.
"""
import asyncio
import sys
import time
from typing import AsyncGenerator

import _path  # noqa: F401
from _helpers import Clock, run_turn, scripted_model, section
from common.config import MODEL
from google.adk.agents import BaseAgent, LlmAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from typing_extensions import override

LABELS = ["E1 function_call", "E2 function_response", "E3 final response"]
SLOW_CONSUMER = 0.2  # time the caller takes to process one event


class Producer(BaseAgent):
    """An agent that timestamps each event as it creates it."""
    log: object = None

    @override
    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        for label in LABELS:
            await asyncio.sleep(0.05)  # model · tool work
            self.log(f"agent  : {label} created")
            yield Event(author=self.name, invocation_id=ctx.invocation_id,
                        content=types.Content(role="model", parts=[types.Part(text=label)]))


def setup(log):
    ss = InMemorySessionService()
    runner = Runner(agent=Producer(name="producer", log=log), app_name="r", session_service=ss)
    return ss, runner


MSG = types.Content(role="user", parts=[types.Part(text="start")])


# ---------------------------------------------------------------- run_async (196)
async def demo_run_async() -> None:
    section("run_async: receive with async for (slide 196)")
    log = Clock()
    ss, runner = setup(log)
    s = await ss.create_session(app_name="r", user_id="u1")
    async for ev in runner.run_async(user_id="u1", session_id=s.id, new_message=MSG):
        log(f"caller : received {ev.content.parts[0].text} → processing {SLOW_CONSUMER}s")
        await asyncio.sleep(SLOW_CONSUMER)
    print("  → the next event is created only after the caller finishes processing and asks for it (production paced by the caller)")


# ---------------------------------------------------------------- run (197)
def demo_run() -> None:
    section("run: receive with a sync for (slide 197 · main text 26)")
    log = Clock()
    ss, runner = setup(log)
    s = asyncio.run(ss.create_session(app_name="r", user_id="u1"))
    for ev in runner.run(user_id="u1", session_id=s.id, new_message=MSG):
        log(f"caller : received {ev.content.parts[0].text} → processing {SLOW_CONSUMER}s")
        time.sleep(SLOW_CONSUMER)
    print("  → a background thread consumes run_async() to the end and queues events; the caller takes them out one by one")
    print("    (still not 'collect everything and return': the first event is received as soon as it is produced)")


# ---------------------------------------------------------------- parallel
tool_log = Clock()


async def search_docs(query: str) -> dict:
    """Searches documents."""
    tool_log("search_docs    start")
    await asyncio.sleep(0.3)
    tool_log("search_docs    end")
    return {"status": "success", "hits": 2}


async def check_calendar(day: str) -> dict:
    """Checks the calendar."""
    tool_log("check_calendar start")
    await asyncio.sleep(0.3)
    tool_log("check_calendar end")
    return {"status": "success", "free": True}


async def demo_parallel() -> None:
    section("parallel: 2 tools in one response → run concurrently (main text 78 · appendix 180)")
    agent = LlmAgent(name="assistant", model=MODEL, tools=[search_docs, check_calendar],
                     before_model_callback=scripted_model([
                         [("search_docs", {"query": "ADK"}), ("check_calendar", {"day": "Friday"})],
                         "Finished searching and checking the calendar."]))
    tool_log.t0 = time.perf_counter()
    await run_turn(agent, "Find ADK docs and check my Friday schedule too")
    print("  → both tools start at the same time and finish together 0.3s later (create_task + gather). Sequentially it would take 0.6s")


async def warm_up() -> None:
    """Runs once in advance so the first run's import delay does not blur the timing comparison."""
    ss, runner = setup(lambda _msg: None)
    s = await ss.create_session(app_name="r", user_id="u1")
    async for _ in runner.run_async(user_id="u1", session_id=s.id, new_message=MSG):
        pass


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    asyncio.run(warm_up())
    names = ["run_async", "run", "parallel"] if which == "all" else [which]
    for n in names:
        if n == "run_async":
            asyncio.run(demo_run_async())
        elif n == "run":
            demo_run()
        elif n == "parallel":
            asyncio.run(demo_parallel())
        else:
            sys.exit(f"Unknown item: {n} (available: run_async, run, parallel, all)")


if __name__ == "__main__":
    main()

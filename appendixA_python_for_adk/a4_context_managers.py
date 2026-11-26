"""Appendix A4 async for · async with (Lecture Notes _20261111f slides 186–187) — runs without an LLM.

Run: python a4_context_managers.py [aiter|awith|acm|aclosing|runner|all]
  aiter    : __aiter__ / __anext__ / StopAsyncIteration — pages one at a time, asynchronously (186)
  awith    : __aenter__ / __aexit__ — cleanup happens even if an exception occurs (186)
  acm      : @asynccontextmanager — before yield is setup, after is cleanup (187, adk web's FastAPI lifespan)
  aclosing : reliably closing an async generator that was exited with break (187, inside Runner)
  runner   : async with Runner(...) — on exit, close() closes toolsets · plugins (186)
"""
import asyncio
import sys
from contextlib import aclosing, asynccontextmanager

import _path  # noqa: F401
from _helpers import section
from common.config import MODEL
from google.adk.agents import LlmAgent
from google.adk.plugins.base_plugin import BasePlugin
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools.base_toolset import BaseToolset


# ---------------------------------------------------------------- aiter (186)
PAGES = [["doc1", "doc2"], ["doc3"], None]  # search result pages (None = end)


async def fetch_page(i: int):
    await asyncio.sleep(0.02)  # I/O to fetch the next page
    return PAGES[i]


class Pages:
    def __init__(self):
        self.i = 0

    def __aiter__(self):
        return self

    async def __anext__(self):
        page = await fetch_page(self.i)
        self.i += 1
        if page is None:
            raise StopAsyncIteration
        return page


async def demo_aiter() -> None:
    section("aiter: async for = __aiter__ + await __anext__ (slide 186)")
    async for page in Pages():
        print(f"  page received: {page}")


# ---------------------------------------------------------------- awith (186)
class Connection:
    async def __aenter__(self):
        await asyncio.sleep(0.01)
        print("  __aenter__: open connection")
        return self

    async def __aexit__(self, exc_type, exc, tb):
        await asyncio.sleep(0.01)
        print(f"  __aexit__ : close connection (exception: {exc_type.__name__ if exc_type else 'none'})")
        return False  # do not swallow the exception

    async def query(self, q: str) -> str:
        if q == "bad":
            raise ValueError("invalid query")
        return f"{q} result"


async def demo_awith() -> None:
    section("awith: __aexit__ runs even if the block raises (slide 186)")
    async with Connection() as conn:
        print("  ", await conn.query("ok"))
    try:
        async with Connection() as conn:
            await conn.query("bad")
    except ValueError as e:
        print(f"  exception seen outside: {e}")


# ---------------------------------------------------------------- acm (187)
@asynccontextmanager
async def lifespan(app: str):
    print(f"  [{app}] service start (where __aenter__ goes)")
    try:
        yield {"db": "connected"}
    finally:
        print(f"  [{app}] service stop (where __aexit__ goes)")


async def demo_acm() -> None:
    section("acm: @asynccontextmanager — setup · cleanup without a class (slide 187)")
    async with lifespan("adk web") as state:
        print(f"  handling request… state={state}")


# ---------------------------------------------------------------- aclosing (187)
async def events():
    try:
        for i in range(1, 4):
            await asyncio.sleep(0.01)
            yield f"E{i}"
    finally:
        print("    [agen] finally: cleaning up remaining work (where after_run callbacks · Task cancellation go)")


async def demo_aclosing() -> None:
    section("aclosing: cleanup runs immediately even on break (slide 187)")
    print("  ① break without aclosing")
    agen = events()
    async for e in agen:
        print(f"    received {e} → break")
        break
    print("    left the block, but finally has not run yet (runs at garbage collection · loop shutdown)")
    await agen.aclose()  # must be closed manually
    print("  ② with aclosing")
    async with aclosing(events()) as agen2:
        async for e in agen2:
            print(f"    received {e} → break")
            break
    print("    aclose() the moment the block exits → finally has already run")


# ---------------------------------------------------------------- runner (186)
class DemoToolset(BaseToolset):
    async def get_tools(self, readonly_context=None):
        return []

    async def close(self) -> None:
        print("  DemoToolset.close(): cleaning up tool resources such as MCP connections")


class DemoPlugin(BasePlugin):
    async def close(self) -> None:
        print("  DemoPlugin.close(): cleaning up plugin resources")


async def demo_runner() -> None:
    section("runner: async with Runner(...) as runner (slide 186)")
    agent = LlmAgent(name="assistant", model=MODEL, tools=[DemoToolset()])
    async with Runner(agent=agent, app_name="demo", session_service=InMemorySessionService(),
                      plugins=[DemoPlugin(name="demo_plugin")]) as runner:
        print(f"  inside the block: using {type(runner).__name__} (call run_async etc. here)")
    print("  left the block → Runner.close() invoked the cleanup above")


DEMOS = {"aiter": demo_aiter, "awith": demo_awith, "acm": demo_acm, "aclosing": demo_aclosing,
         "runner": demo_runner}


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    names = list(DEMOS) if which == "all" else [which]
    for n in names:
        if n not in DEMOS:
            sys.exit(f"Unknown item: {n} (available: {', '.join(DEMOS)}, all)")
        asyncio.run(DEMOS[n]())


if __name__ == "__main__":
    main()

"""Appendix A2 Concurrency control (Lecture Notes _20261111f slides 179–181) — runs without an LLM.

Run: python a2_concurrency.py [lock|semaphore|event|gather|taskgroup|timeout|contextvars|all]
  lock        : race condition in 'read → modify → write' with an await in between, and asyncio.Lock (179)
  semaphore   : at most N at a time — staying within LLM request limits (179)
  event       : reproducing the 'wait until saved' handshake of the ADK event queue (179)
  gather      : ADK parallel tool call pattern — cancel leftover Tasks manually on failure (180)
  taskgroup   : TaskGroup auto-cancels + ExceptionGroup, except* (180)
  timeout     : asyncio.timeout() and TimeoutError (181)
  contextvars : values seen separately per Task (181)
"""
import asyncio
import contextvars
import sys

import _path  # noqa: F401
from _helpers import Clock, section


# ---------------------------------------------------------------- lock (179)
async def demo_lock() -> None:
    section("lock: when cooperative multitasking still needs a lock (slide 179)")

    async def add(shared: dict, lock: asyncio.Lock | None) -> None:
        async def body():
            value = shared["count"]  # read
            await asyncio.sleep(0)  # another coroutine cuts in between awaits
            shared["count"] = value + 1  # write
        if lock:
            async with lock:
                await body()
        else:
            await body()

    for lock in (None, asyncio.Lock()):
        shared = {"count": 0}
        await asyncio.gather(*(add(shared, lock) for _ in range(100)))
        label = "with Lock" if lock else "without Lock"
        print(f"  {label}: added 100 times, count = {shared['count']}")


# ---------------------------------------------------------------- semaphore (179)
async def demo_semaphore() -> None:
    section("semaphore: at most 3 at a time (slide 179)")
    sem = asyncio.Semaphore(3)
    running, peak = 0, 0

    async def ask(i: int) -> str:
        nonlocal running, peak
        async with sem:
            running += 1
            peak = max(peak, running)
            await asyncio.sleep(0.05)  # simulates an LLM call
            running -= 1
            return f"answer{i}"

    answers = await asyncio.gather(*(ask(i) for i in range(10)))
    print(f"  processed 10 requests → {len(answers)} responses, max running at once = {peak}")


# ---------------------------------------------------------------- event (179)
async def demo_event() -> None:
    section("event: 'wait until saved to the session' handshake (slide 179 · ADK InvocationContext)")
    log = Clock()
    queue: asyncio.Queue = asyncio.Queue()
    session: list[str] = []

    async def agent() -> None:  # producer: puts an event and waits until it is saved
        for name in ("function_call", "function_response", "final response"):
            done = asyncio.Event()
            await queue.put((name, done))
            log(f"agent : put {name} → waiting for save")
            await done.wait()
            log(f"agent : {name} saved → continue")
        await queue.put((None, None))

    async def runner() -> None:  # consumer: takes it out, saves it, and signals
        while True:
            name, done = await queue.get()
            if name is None:
                break
            await asyncio.sleep(0.05)  # simulates append_event (DB write)
            session.append(name)
            log(f"runner: {name} saved to session · yield")
            done.set()

    await asyncio.gather(agent(), runner())
    print(f"  session: {session}")


# ---------------------------------------------------------------- gather (180)
async def run_tool(name: str, delay: float, fail: bool = False) -> str:
    try:
        await asyncio.sleep(delay)
        if fail:
            raise RuntimeError(f"{name} failed")
        return f"{name} result"
    except asyncio.CancelledError:
        print(f"  {name}: cancelled")
        raise


async def demo_gather() -> None:
    section("gather: ADK parallel tool call pattern (slide 180 · summary of flows/llm_flows/functions.py)")
    function_calls = [("search", 0.3, False), ("weather", 0.05, True), ("calendar", 0.3, False)]
    tasks = [asyncio.create_task(run_tool(*fc)) for fc in function_calls]
    try:
        print("  results:", await asyncio.gather(*tasks))
    except Exception as e:
        still = sum(1 for t in tasks if not t.done())
        print(f"  gather raised the first exception: {e!r} — still running: {still}")
        for t in tasks:
            if not t.done():
                t.cancel()  # cancel the remaining tools
        await asyncio.gather(*tasks, return_exceptions=True)
        print(f"  all done after cleanup: {all(t.done() for t in tasks)}")


# ---------------------------------------------------------------- taskgroup (180)
async def demo_taskgroup() -> None:
    section("taskgroup: auto-cancel + ExceptionGroup (slide 180 · ADK ParallelAgent)")
    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(run_tool("researcher", 0.3))
            tg.create_task(run_tool("writer", 0.05, fail=True))
            tg.create_task(run_tool("reviewer", 0.05, fail=True))
    except* RuntimeError as eg:
        print(f"  except* RuntimeError: {[str(e) for e in eg.exceptions]}")


# ---------------------------------------------------------------- timeout (181)
async def demo_timeout() -> None:
    section("timeout: asyncio.timeout() (slide 181)")

    async def call_llm(sec: float) -> str:
        await asyncio.sleep(sec)
        return "response"

    for sec in (0.05, 0.5):
        try:
            async with asyncio.timeout(0.2):
                r = await call_llm(sec)
            print(f"  call taking {sec}s → {r}")
        except TimeoutError:
            print(f"  call taking {sec}s → TimeoutError (caught outside the block) → {{'status': 'timeout'}}")


# ---------------------------------------------------------------- contextvars (181)
request_id: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")


def log_line(msg: str) -> None:  # sees the current Task's value without receiving it as an argument
    print(f"  [rid={request_id.get()}] {msg}")


async def handle(rid: str) -> None:
    request_id.set(rid)
    await asyncio.sleep(0.01)
    log_line("model call")
    await asyncio.sleep(0.01)
    log_line("tool call")


async def demo_contextvars() -> None:
    section("contextvars: values seen separately per Task (slide 181)")
    await asyncio.gather(handle("req-A"), handle("req-B"))
    log_line("the main Task's value is unchanged")


DEMOS = {"lock": demo_lock, "semaphore": demo_semaphore, "event": demo_event, "gather": demo_gather,
         "taskgroup": demo_taskgroup, "timeout": demo_timeout, "contextvars": demo_contextvars}


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    names = list(DEMOS) if which == "all" else [which]
    for n in names:
        if n not in DEMOS:
            sys.exit(f"Unknown item: {n} (available: {', '.join(DEMOS)}, all)")
        asyncio.run(DEMOS[n]())


if __name__ == "__main__":
    main()

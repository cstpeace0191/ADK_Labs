"""Appendix A1 Async · asyncio (Lecture Notes _20261111f slides 165–178) — runs without an LLM.

Run: python a1_async_basics.py [sync|await|suspend|bytecode|loop|order|objects|run|all]
  sync     : sync vs. async timing comparison (165, 168)
  await    : while paused at await, other coroutines run (169)
  suspend  : when does await pause — a coroutine that finishes immediately does not yield (170)
  bytecode : bytecode of `answer = await call_llm(q)` (171)
  loop     : peeking into the event loop's _ready · _scheduled queues (172–174)
  order    : scheduling order experiment (175)
  objects  : coroutine · Task · Future · TaskGroup (176)
  run      : rules of asyncio.run() — cannot be called inside a running loop; leftover Tasks are cancelled (178)
"""
import asyncio
import dis
import sys
import time
import warnings

import _path  # noqa: F401
from _helpers import Clock, section


# ---------------------------------------------------------------- sync (165, 168)
def fetch_sync(name: str, sec: float) -> str:
    time.sleep(sec)  # the thread blocks
    return name


async def fetch(name: str, sec: float) -> str:
    await asyncio.sleep(sec)  # yields to the loop
    return name


async def demo_sync() -> None:
    section("sync: the same work done sync and async (slides 165 · 168)")
    t = time.perf_counter()
    [fetch_sync(n, 0.3) for n in "ABC"]
    print(f"  sync   : {time.perf_counter() - t:.2f}s  (0.3s × 3 — waits add up)")
    t = time.perf_counter()
    await asyncio.gather(*(fetch(n, 0.3) for n in "ABC"))
    print(f"  async  : {time.perf_counter() - t:.2f}s  (waits overlap)")


# ---------------------------------------------------------------- await (169)
async def demo_await() -> None:
    section("await: pause until the result arrives and yield to the loop (slide 169)")
    log = Clock()

    async def call_llm(q: str) -> str:
        await asyncio.sleep(0.3)  # simulates waiting for an LLM response
        return f"answer to '{q}'"

    async def handle(q: str) -> str:
        log("handle: before request")
        answer = await call_llm(q)  # ① pauses here if needed
        log(f"handle: response → {answer}")  # ③ resumes with the result
        return answer

    async def other() -> None:
        for i in range(3):
            log(f"other coroutine {i + 1}")  # ② meanwhile the loop does other work
            await asyncio.sleep(0.1)

    await asyncio.gather(handle("Seoul weather"), other())


# ---------------------------------------------------------------- suspend (170)
async def demo_suspend() -> None:
    section("suspend: awaiting a coroutine that finishes immediately does not pause (slide 170)")

    async def quick() -> str:
        return "quick"

    async def other() -> None:
        print("  other runs")

    asyncio.create_task(other())
    print("  1:", await quick())  # no pause → other has not run yet
    print("  2:", await quick())
    await asyncio.sleep(0)  # first yield happens here (bare yield)
    print("  3: after sleep(0)")


# ---------------------------------------------------------------- bytecode (171)
def demo_bytecode() -> None:
    section(f"bytecode: answer = await call_llm(q) (slide 171 · Python {sys.version_info.major}.{sys.version_info.minor})")

    async def call_llm(q):
        return q

    async def handle(q):
        answer = await call_llm(q)
        return answer

    keep = {"CALL", "GET_AWAITABLE", "LOAD_CONST", "SEND", "YIELD_VALUE", "RESUME",
            "JUMP_BACKWARD_NO_INTERRUPT", "END_SEND", "STORE_FAST"}
    for ins in dis.get_instructions(handle):
        if ins.opname in keep:
            print(f"  {ins.opname:<28} {ins.argrepr}")
    print("  → SEND/YIELD_VALUE delegates execution to the sub-coroutine and passes control up when there is something to wait for")
    print("    (Python 3.12 has slightly different instruction names than 3.11, e.g. END_SEND)")


# ---------------------------------------------------------------- loop (172-155)
async def demo_loop() -> None:
    section("loop: the event loop's queues (slides 172–174)")
    loop = asyncio.get_running_loop()
    print(f"  loop type: {type(loop).__name__} (Windows default is the IOCP-based Proactor)")
    ready0 = len(loop._ready)  # noqa: SLF001 — peeking at internals for learning purposes
    loop.call_soon(print, "  (call_soon callback runs)")
    loop.call_later(0.05, print, "  (call_later callback runs)")
    task = asyncio.create_task(asyncio.sleep(0))
    print(f"  _ready     : {ready0} → {len(loop._ready)}  (call_soon + create_task's __step)")  # noqa: SLF001
    when = [round(h.when() - loop.time(), 3) for h in loop._scheduled]  # noqa: SLF001
    print(f"  _scheduled : {len(loop._scheduled)} item(s), time left ≈ {when}s (call_later timer)")  # noqa: SLF001
    await task
    await asyncio.sleep(0.1)
    print("  → the unit the loop runs is not a coroutine but a callback (Handle)")


# ---------------------------------------------------------------- order (175)
async def demo_order() -> None:
    section("order: following the scheduling order (slide 175)")
    log = Clock()

    async def job(name: str, delay: float) -> None:
        log(f"{name} start")
        await asyncio.sleep(delay)
        log(f"{name} end")

    loop = asyncio.get_running_loop()
    loop.call_soon(log, "call_soon callback")
    loop.call_later(0.15, log, "call_later callback")
    await asyncio.gather(job("A", 0.2), job("B", 0.1), job("C", 0))
    await asyncio.sleep(0)


# ---------------------------------------------------------------- objects (176)
async def demo_objects() -> None:
    section("objects: coroutine · Task · Future · TaskGroup (slide 176)")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        coro = fetch("X", 0)
        print(f"  result of calling fetch(): {type(coro).__name__} — not run yet")
        del coro
        import gc
        gc.collect()
    print(f"  if discarded without await: {[str(w.message) for w in caught][:1]}")

    task = asyncio.create_task(fetch("T", 0.01))
    print(f"  Is a Task a Future? {isinstance(task, asyncio.Future)}")
    print(f"  await task → {await task!r}")

    async def ok(n):
        await asyncio.sleep(0.2)
        print(f"  ok{n} done (this line is not printed if cancelled)")

    async def boom():
        await asyncio.sleep(0.05)
        raise ValueError("boom")

    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(ok(1))
            tg.create_task(boom())
    except* ValueError as eg:
        print(f"  TaskGroup: one fails → the rest are cancelled, received as ExceptionGroup: {eg.exceptions}")


# ---------------------------------------------------------------- run (178)
async def _inner() -> str:
    return "inner"


async def demo_run_inside_loop() -> None:
    coro = _inner()
    try:
        asyncio.run(coro)
    except RuntimeError as e:
        coro.close()
        print(f"  asyncio.run() inside a loop: RuntimeError — {e}")


def demo_run() -> None:
    section("run: rules of asyncio.run() (slide 178)")
    asyncio.run(demo_run_inside_loop())

    async def main():
        async def background():
            try:
                await asyncio.sleep(10)
            except asyncio.CancelledError:
                print("  leftover Task: cancelled because main() finished (CancelledError)")
                raise
        asyncio.create_task(background())
        await asyncio.sleep(0.01)
        return "main result"

    print(f"  asyncio.run(main()) → {asyncio.run(main())!r}")


ASYNC = {"sync": demo_sync, "await": demo_await, "suspend": demo_suspend,
         "loop": demo_loop, "order": demo_order, "objects": demo_objects}
SYNC = {"bytecode": demo_bytecode, "run": demo_run}
ORDER = ["sync", "await", "suspend", "bytecode", "loop", "order", "objects", "run"]


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    names = ORDER if which == "all" else [which]
    for n in names:
        if n in ASYNC:
            asyncio.run(ASYNC[n]())
        elif n in SYNC:
            SYNC[n]()
        else:
            sys.exit(f"Unknown item: {n} (available: {', '.join(ORDER)}, all)")


if __name__ == "__main__":
    main()

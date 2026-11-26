"""part08 multi-agent lab runner (Gemini key required).

Run: python run_multi_agent.py [help_desk|pipeline|travel|all]
"""
import asyncio
import sys

import _path  # noqa: F401
from common.bootstrap import require_llm
from common.runner_util import Session


async def demo_help_desk():
    from help_desk.agent import root_agent
    chat = Session(root_agent, app_name="help")
    await chat.send("Hello!")                                   # answered directly
    await chat.send("Why did the payment for INV-2026-001 fail?")  # → transfer to billing_agent
    await chat.send("Also, the app keeps kicking me out at login")  # → tech_agent


async def demo_pipeline():
    from report_pipeline.agent import root_agent
    chat = Session(root_agent, app_name="report", verbose=False)
    await chat.send("Topic: HITL features of agent frameworks")
    state = (await chat.get_session()).state
    print("\nFinal draft:\n", state.get("draft"))


async def demo_travel():
    from travel_planner.agent import root_agent
    chat = Session(root_agent, app_name="travel")
    await chat.send("I'm planning a trip to Jeju on 2026-12-05. Check the weather and book a flight too")
    await chat.send("A window seat, and a morning flight would be nice")  # answers the task-mode sub-agent's question


DEMOS = {"help_desk": demo_help_desk, "pipeline": demo_pipeline, "travel": demo_travel}

if __name__ == "__main__":
    require_llm()
    which = sys.argv[1] if len(sys.argv) > 1 else "help_desk"
    for name, fn in DEMOS.items():
        if which in (name, "all"):
            print(f"\n================ {name} ================")
            asyncio.run(fn())

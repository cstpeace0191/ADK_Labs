"""part10 Dynamic · HITL · Retry lab runner (everything runs without an LLM).

Run: python run_part10.py [dynamic|parallel|hitl|feedback|gate|retry|all]
"""
import asyncio
import logging
import sys

import _path  # noqa: F401
from common.runner_util import Session

logging.getLogger("google_adk").setLevel(logging.ERROR)  # hide retry traceback logs


async def demo_dynamic():
    from dynamic_workflow.agent import root_agent
    r = await Session(root_agent, app_name="dyn", verbose=False).send("go")
    assert r.final_text == "sum of squares=14"


async def demo_parallel():
    from dynamic_parallel.agent import root_agent
    await Session(root_agent, app_name="par", verbose=False).send("ADK, LangGraph, AutoGen")


async def demo_hitl():
    from hitl_workflow.agent import root_agent
    chat = Session(root_agent, app_name="hitl", verbose=False)
    r = await chat.send("start")
    # ... even if the process exits and a human answers days later, it resumes as long as the session record remains
    await chat.resume_input(r.pending, "21")


async def demo_feedback():
    from feedback_workflow.agent import root_agent
    chat = Session(root_agent, app_name="fb", verbose=False)
    r = await chat.send("Seoul")
    await chat.resume_input(r.pending, {"liked": ["Palace walk", "Han River bike ride"], "comment": "mostly mornings"})


async def demo_gate():
    from approval_gate.agent import root_agent
    for decision in ({"approve": True, "note": "regular customer"}, {"approve": False, "note": "policy violation"}):
        chat = Session(root_agent, app_name="gate", verbose=False)
        r = await chat.send("ORD-777")
        await chat.resume_input(r.pending, decision)
        print("   audit_log:", (await chat.get_session()).state.get("audit_log"))


async def demo_retry():
    from retry_workflow.agent import root_agent
    r = await Session(root_agent, app_name="retry", verbose=False).send("Busan")
    assert "succeeded on attempt 3" in r.final_text


DEMOS = {"dynamic": demo_dynamic, "parallel": demo_parallel, "hitl": demo_hitl,
         "feedback": demo_feedback, "gate": demo_gate, "retry": demo_retry}

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, fn in DEMOS.items():
        if which in (name, "all"):
            print(f"\n================ {name} ================")
            asyncio.run(fn())

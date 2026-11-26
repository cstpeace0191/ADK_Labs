"""part09 Graph Workflow lab runner.

Run: python run_workflows.py [route|fan|loop|refund|expense|seq|all]
  route · fan · loop · refund · expense : can run without an LLM (refund/expense use LLM nodes if a key is present)
  seq                                   : includes Agent nodes → Gemini key required
"""
import asyncio
import sys

import _path  # noqa: F401
from common.bootstrap import has_llm_credentials
from common.runner_util import Session


async def demo_route():
    from route_workflow.agent import root_agent
    chat = Session(root_agent, app_name="route", verbose=False)
    assert "auto-approved $42" in (await chat.send("42")).final_text
    assert "needs review $250" in (await chat.send("250")).final_text


async def demo_fan():
    from fan_workflow.agent import root_agent
    r = await Session(root_agent, app_name="fan", verbose=False).send("go")
    assert "'a': 'A'" in r.final_text and "'b': 'B'" in r.final_text


async def demo_loop():
    from loop_workflow.agent import root_agent
    r = await Session(root_agent, app_name="loop").send("go")
    assert r.outputs[-1] == "finished after 3 revisions"


async def demo_refund():
    from refund_workflow.agent import root_agent
    await Session(root_agent, app_name="refund", verbose=False).send("ORD-1")  # auto-approved
    await Session(root_agent, app_name="refund", verbose=False).send("ORD-3")  # denied
    chat = Session(root_agent, app_name="refund", verbose=False)
    r = await chat.send("ORD-2")                                             # human review
    assert r.pending, "should be paused by RequestInput"
    await chat.resume_input(r.pending, {"approve": True, "note": "exception approved for VIP customer"})


async def demo_expense():
    from expense_workflow.agent import root_agent
    await Session(root_agent, app_name="expense", verbose=False).send(
        "from: kim@corp.com amount: 42 category: meal desc: team lunch")
    chat = Session(root_agent, app_name="expense", verbose=False)
    r = await chat.send("from: lee@corp.com amount: 780 category: travel desc: Busan business trip KTX+hotel")
    assert r.pending
    await chat.resume_input(r.pending, "yes")


async def demo_seq():
    if not has_llm_credentials():
        print("(seq: skipped because there is no Gemini key)")
        return
    from seq_workflow.agent import root_agent
    await Session(root_agent, app_name="seq").send("start")


DEMOS = {"route": demo_route, "fan": demo_fan, "loop": demo_loop,
         "refund": demo_refund, "expense": demo_expense, "seq": demo_seq}

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, fn in DEMOS.items():
        if which in (name, "all"):
            print(f"\n================ {name} ================")
            asyncio.run(fn())

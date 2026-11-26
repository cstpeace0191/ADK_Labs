"""part14_lab capstone lab: growing an academic-inquiry agent step by step.

Run: python run_lab.py [1|2|3|4|5|7|all]
  Steps 1·2·3 : LlmAgent → Gemini key required (step 3's personal-data blocking works without a key)
  Steps 4·5   : Workflow → runs without a key (only the general-inquiry node uses an LLM if a key is present)
  Step 7      : observe steps 4·5 with OpenTelemetry → runs without a key (for step 6 adk eval, see README)
Login information is injected as the session's initial State: user:student_id, user:name
"""
import asyncio
import logging
import sys

import _path  # noqa: F401
from common.bootstrap import has_llm_credentials
from common.runner_util import Session

logging.getLogger("google_adk").setLevel(logging.ERROR)
LOGIN = {"user:student_id": "S001", "user:name": "Kim Chulsoo"}


async def step1():
    from step1_basic.agent import root_agent
    await Session(root_agent, app_name="lab").send("When is the course add/drop period?")


async def step2():
    from step2_tools.agent import root_agent
    chat = Session(root_agent, app_name="lab", state=LOGIN)
    await chat.send("Tell me my courses and total credits this semester")
    await chat.send("What's my grade in Linear Algebra?")
    print("   state.last_courses =", (await chat.get_session()).state.get("last_courses"))


async def step3():
    from step3_callback.agent import root_agent
    chat = Session(root_agent, app_name="lab", state=LOGIN)
    r = await chat.send("My student ID is 20261234 and password: abc123, please tell me my grades")
    assert "personal information" in r.final_text
    if has_llm_credentials():
        await chat.send("Tell me my grade for CS1O1")  # typo (O) → format validation in before_tool_callback


async def step4():
    from step4_workflow.agent import root_agent
    for q in ["Show me all my grades", "What's my grade in CS101?", "Tell me my courses this semester",
              "Look it up with resident number 900101-1234567", "What are the library hours?"]:
        await Session(root_agent, app_name="lab", state=LOGIN, verbose=False).send(q)


async def step5():
    from step5_hitl_retry.agent import root_agent
    chat = Session(root_agent, app_name="lab", state=LOGIN, verbose=False)
    r = await chat.send("I want to drop MA110")  # external API retries → pauses at the approval request
    assert r.pending
    await chat.resume_input(r.pending, {"confirm": True, "reason": "too many credits"})
    await chat.send("Tell me my courses this semester")
    chat2 = Session(root_agent, app_name="lab", state=LOGIN, verbose=False)
    r = await chat2.send("Drop AI201")
    await chat2.resume_input(r.pending, {"confirm": False, "reason": "changed my mind"})


async def step7():
    from step7_observability.observe import observe
    summary = await observe()
    assert summary["traces"] >= 5 and not summary["leaks"]


STEPS = {"1": step1, "2": step2, "3": step3, "4": step4, "5": step5, "7": step7}

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for k, fn in STEPS.items():
        if which in (k, "all"):
            print(f"\n================ step {k} ================")
            if k in ("1", "2") and not has_llm_credentials():
                print("(skipped because there is no Gemini key)")
                continue
            asyncio.run(fn())

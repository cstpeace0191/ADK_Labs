"""Lecture Notes Part 4, slide 56: Running from a program — Runner + SessionService.

Conversations are identified by three axes, app_name · user_id · session_id,
and the initial State is injected with create_session(state=...).

Run: python run_with_runner.py [weather|tutor|reviewer|planner|litellm|all]
"""
import asyncio
import sys

import _path  # noqa: F401
from common.bootstrap import require_llm
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types


async def ask(agent, text: str, state: dict | None = None) -> dict:
    ss = InMemorySessionService()
    runner = Runner(agent=agent, app_name="demo", session_service=ss)
    session = await ss.create_session(app_name="demo", user_id="u1", state=state or {})
    msg = types.Content(role="user", parts=[types.Part(text=text)])
    print(f"\n[{agent.name}] user> {text}")
    async for ev in runner.run_async(user_id="u1", session_id=session.id, new_message=msg):
        for fc in ev.get_function_calls():
            print("   tool:", fc.name, fc.args)
        if ev.content and ev.content.parts:
            for p in ev.content.parts:
                if p.thought and p.text:
                    print("   (thought)", p.text.strip()[:200])
        if ev.is_final_response() and ev.content and ev.content.parts:
            print("   final:", "".join(p.text or "" for p in ev.content.parts if not p.thought).strip())
    s = await ss.get_session(app_name="demo", user_id="u1", session_id=session.id)
    return dict(s.state)


async def main(which: str):
    require_llm()
    if which in ("weather", "all"):
        from weather_agent.agent import root_agent
        await ask(root_agent, "Weather in Seoul?", state={"course": "Agentic AI"})
        await ask(root_agent, "Weather in Jeju?", state={"course": "Agentic AI"})
    if which in ("tutor", "all"):
        from tutor_agent.agent import root_agent
        await ask(root_agent, "What is a Runner?", state={"course": "Agentic AI", "user:name": "Kim Chulsoo"})
    if which in ("reviewer", "all"):
        from reviewer_agent.agent import root_agent
        state = await ask(root_agent, "def div(a, b):\n    return a / b")
        print("   state['review'] =", state.get("review"))
    if which in ("planner", "all"):
        from planner_agent.agent import react_agent, thinking_agent
        await ask(thinking_agent, "What is 17 x 23?")
        await ask(react_agent, "Plan a one-day weekend trip in Seoul in 3 steps.")
    if which in ("litellm", "all"):
        from litellm_agent.agent import root_agent
        await ask(root_agent, "Hi?")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "all"))

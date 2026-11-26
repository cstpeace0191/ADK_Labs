"""part06_tools lab runner (Gemini key required).

Run: python run_tools.py [shop|analyst|mcp|openapi|refund|all]   (Lecture Notes Part 6, slides 75-82)
  shop    : Function Tool + ToolContext state + confirmation before payment (require_confirmation)
  analyst : AgentTool (google_search agent, code execution agent)
  mcp     : MCP filesystem server (Node.js required)
  openapi : OpenAPI Toolset (first run python openapi_agent/hr_mock_server.py)
  refund  : LongRunningFunctionTool — the approval result is injected later
  (The Skills/SkillToolset lab is in Part 5 → ../part05_skills/run_skills.py)
"""
import asyncio
import sys

import _path  # noqa: F401
from common.bootstrap import require_llm
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types


class Chat:
    def __init__(self, agent):
        self.ss = InMemorySessionService()
        self.runner = Runner(agent=agent, app_name="tools", session_service=self.ss)
        self.sid = None
        self.pending_calls = []  # function_calls awaiting long-running completion/confirmation

    async def send(self, content: types.Content, label: str):
        if self.sid is None:
            self.sid = (await self.ss.create_session(app_name="tools", user_id="u1")).id
        print(f"\n{label}")
        self.pending_calls = []
        async for ev in self.runner.run_async(user_id="u1", session_id=self.sid, new_message=content):
            long_ids = set(ev.long_running_tool_ids or [])
            for fc in ev.get_function_calls():
                waiting = fc.id in long_ids or fc.name == "adk_request_confirmation"
                print(f"   tool call{' (pending)' if waiting else ''}: {fc.name} {fc.args}")
                if waiting:
                    self.pending_calls.append(fc)
            for fr in ev.get_function_responses():
                print(f"   tool resp: {fr.name} -> {fr.response}")
            if ev.actions and ev.actions.state_delta:
                print("   state_delta:", dict(ev.actions.state_delta))
            if ev.is_final_response() and ev.content and ev.content.parts and ev.content.parts[0].text:
                print("   final:", ev.content.parts[0].text.strip())

    async def say(self, text: str):
        await self.send(types.Content(role="user", parts=[types.Part(text=text)]), f"[user] {text}")

    async def reply_function(self, fc, response: dict):
        part = types.Part(function_response=types.FunctionResponse(id=fc.id, name=fc.name, response=response))
        await self.send(types.Content(role="user", parts=[part]), f"[system → {fc.name}] {response}")


async def demo_shop():
    from shop_agent.agent import root_agent
    chat = Chat(root_agent)
    await chat.say("Add 1 keyboard and 2 mice to my cart")
    await chat.say("Show me my cart")
    await chat.say("Check out")
    for fc in chat.pending_calls:  # adk_request_confirmation
        await chat.reply_function(fc, {"confirmed": True})


async def demo_analyst():
    from analyst_agent.agent import root_agent
    chat = Chat(root_agent)
    await chat.say("Search for the latest Python version of Google ADK and tell me")
    await chat.say("Calculate the sum of the primes from 1 to 100")


async def demo_mcp():
    from mcp_agent.agent import fs_tools, root_agent
    try:
        chat = Chat(root_agent)
        await chat.say("What files are in the reports folder, and what is the Q3 sales issue?")
    finally:
        await fs_tools.close()


async def demo_openapi():
    from openapi_agent.agent import root_agent
    chat = Chat(root_agent)
    await chat.say("How many days of annual leave does employee E1001 have left?")
    await chat.say("What company holidays are left this year?")


async def demo_refund():
    from refund_agent.agent import root_agent
    chat = Chat(root_agent)
    await chat.say("Refund 35000 KRW for order ORD-1001")
    # ... assume that some time later the manager's approval result arrives from an external system
    for fc in chat.pending_calls:
        await chat.reply_function(fc, {"status": "approved", "ticket": "TICKET-0001",
                                       "approver": "manager_kim"})


DEMOS = {"shop": demo_shop, "analyst": demo_analyst, "mcp": demo_mcp,
         "openapi": demo_openapi, "refund": demo_refund}

if __name__ == "__main__":
    require_llm()
    which = sys.argv[1] if len(sys.argv) > 1 else "shop"
    for name, fn in DEMOS.items():
        if which in (name, "all"):
            print(f"\n================ {name} ================")
            asyncio.run(fn())

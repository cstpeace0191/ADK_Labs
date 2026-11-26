"""Lecture Notes Part 7, slide 87: end of session → add_session_to_memory → preload/load in the next session (Gemini key required).

In production, use VertexAiMemoryBankService (automatic fact extraction and merging) instead of InMemoryMemoryService.
Run: python run_memory.py
"""
import asyncio

import _path  # noqa: F401
from common.bootstrap import require_llm
from common.runner_util import Session
from google.adk.memory import InMemoryMemoryService
from google.adk.sessions import InMemorySessionService
from memory_agent.agent import root_agent


async def main():
    require_llm()
    ss = InMemorySessionService()
    memory = InMemoryMemoryService()

    print("=== Session 1: share some facts")
    s1 = Session(root_agent, app_name="mem", user_id="u1", session_service=ss, memory_service=memory)
    await s1.send("I can't eat spicy food, and I have a business trip to Busan next Tuesday.")
    # when the session ends, move it to long-term memory
    await memory.add_session_to_memory(await s1.get_session())
    print("→ Saved session 1 to Memory")

    print("\n=== Session 2: new conversation (State is empty)")
    s2 = Session(root_agent, app_name="mem", user_id="u1", session_service=ss, memory_service=memory)
    await s2.send("Recommend a dinner menu for my business trip destination")


if __name__ == "__main__":
    asyncio.run(main())

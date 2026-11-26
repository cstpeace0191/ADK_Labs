"""Lecture Notes Part 7, slides 85-86: State prefixes + DatabaseSessionService (SQLite) persistence (Gemini key required).

- When you tell your name in session 1, user:name is saved.
- user:name is also visible in a 'new' session 2 of the same user (session-scoped visits start from 0).
- Because it is saved in sessions.db, user:/app: values remain even if you run the program again.
- Anti-pattern: directly modifying an object obtained with get_session() (session.state["x"]=...) is not persisted.

Run: python run_state_sessions.py
"""
import asyncio
from pathlib import Path

import _path  # noqa: F401
from common.bootstrap import require_llm
from common.runner_util import Session
from google.adk.sessions import DatabaseSessionService
from state_agent.agent import root_agent

DB = Path(__file__).with_name("sessions.db")


async def main():
    require_llm()
    # async with: closes the DB engine at the end (otherwise the process won't exit because of the aiosqlite thread)
    async with DatabaseSessionService(db_url=f"sqlite+aiosqlite:///{DB.as_posix()}") as ss:
        print("=== Session 1")
        s1 = Session(root_agent, app_name="state_demo", user_id="u1", session_service=ss,
                     state={"app:notice": "No class this Friday"})
        await s1.send("Hi, I'm Kim Chulsoo")
        await s1.send("Visiting once more!")
        print("Session 1 state:", (await s1.get_session()).state)

        print("\n=== Session 2 (same user, new conversation)")
        s2 = Session(root_agent, app_name="state_demo", user_id="u1", session_service=ss)
        await s2.send("Do you remember my name?")
        st = (await s2.get_session()).state
        print("Session 2 state:", st)
        print("→ user:name kept:", st.get("user:name"), "/ visits (session scope):", st.get("visits"),
              "/ temp:last_tool not saved:", "temp:last_tool" not in st)


if __name__ == "__main__":
    asyncio.run(main())

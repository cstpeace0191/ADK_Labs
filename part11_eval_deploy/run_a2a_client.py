"""Lecture Notes Part 11, slide 128: Running the A2A consumer side (Gemini key required).

Terminal A (a2a_demo folder):  uvicorn prime_agent.agent:a2a_app --port 8001
Terminal B (part11_eval_deploy): python run_a2a_client.py
"""
import asyncio
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE / "a2a_demo")]
import common.bootstrap  # noqa: E402,F401
from common.bootstrap import require_llm  # noqa: E402
from common.runner_util import Session  # noqa: E402


async def main():
    require_llm()
    import httpx
    try:
        httpx.get("http://localhost:8001/.well-known/agent-card.json", timeout=3).raise_for_status()
    except Exception:
        print("The prime_agent A2A server is not running. From the a2a_demo folder: uvicorn prime_agent.agent:a2a_app --port 8001")
        return
    from host_agent.agent import root_agent
    chat = Session(root_agent, app_name="a2a_host")
    await chat.send("Roll 3 dice and check whether the numbers rolled are prime")


if __name__ == "__main__":
    asyncio.run(main())

"""Lecture Notes Part 7, slides 88-89: Callback guardrails + AuditPlugin.

1) Blocked-word input → before_model_callback blocks it without calling the LLM (works without a key)
2) qty>10 → before_tool_callback blocks the tool run and returns an error dict (Gemini key required)
3) Normal request → AuditPlugin records the tool run time (Gemini key required)

Run: python run_callbacks.py
"""
import asyncio

import _path  # noqa: F401
from audit_plugin import AuditPlugin
from common.bootstrap import has_llm_credentials
from common.runner_util import Session
from guarded_agent.agent import root_agent


async def main():
    audit = AuditPlugin()
    chat = Session(root_agent, app_name="guard", plugins=[audit])

    r = await chat.send("My resident registration number is 900101-1234567")
    assert r.final_text == "Sensitive information cannot be processed."
    print("   → state.blocked_count =", (await chat.get_session()).state.get("blocked_count"))

    if not has_llm_credentials():
        print("\n(No Gemini key, so steps 2) and 3) are skipped)")
        return
    await chat.send("Add 20 of SKU-123")
    await chat.send("Add 2 of SKU-123")
    print("\nAudit log:", audit.log)


if __name__ == "__main__":
    asyncio.run(main())

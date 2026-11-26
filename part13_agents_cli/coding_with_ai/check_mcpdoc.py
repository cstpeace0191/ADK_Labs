"""Starts the ADK Docs MCP server (mcpdoc) directly to check the tools a coding agent receives.

It does the same thing a coding agent (Claude Code · Antigravity · Cursor) does:
  1) runs `uvx --from mcpdoc --with "mcp<2" mcpdoc --urls AgentDevelopmentKit:https://adk.dev/llms.txt --transport stdio`
  2) MCP initialize → tools/list → tools/call

Run (an mcp 1.x client is needed, so uv creates a temporary environment):
  uv run --no-project --with "mcp<2" python check_mcpdoc.py
"""
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# the same command as the setup in the official docs (adk.dev/tutorials/coding-with-ai)
SERVER = StdioServerParameters(
    command="uvx",
    args=["--from", "mcpdoc", "--with", "mcp<2", "mcpdoc",
          "--urls", "AgentDevelopmentKit:https://adk.dev/llms.txt",
          "--transport", "stdio"],
)


async def main() -> None:
    async with stdio_client(SERVER) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("[tools]", [t.name for t in tools.tools])

            # ① registered doc sources (llms.txt URL)
            res = await session.call_tool("list_doc_sources", {})
            print("[list_doc_sources]", res.content[0].text.strip())

            # ② read the llms.txt index: the coding agent picks the pages it needs from here
            res = await session.call_tool("fetch_docs", {"url": "https://adk.dev/llms.txt"})
            text = res.content[0].text
            print(f"[fetch_docs llms.txt] {len(text)} chars")
            for line in text.splitlines():
                if "graphs/retry" in line or "coding-with-ai" in line:
                    print("   ", line.strip()[:120])

            # ③ read an actual doc page (e.g. node retries)
            res = await session.call_tool("fetch_docs", {"url": "https://adk.dev/graphs/retry/"})
            page = res.content[0].text
            print(f"[fetch_docs graphs/retry] {len(page)} chars, contains 'max_attempts'={('max_attempts' in page)}")


if __name__ == "__main__":
    asyncio.run(main())

"""Lecture Notes Part 6, slide 80: MCP Toolset — connecting external tools (a filesystem server) via a standard protocol.

Requires: Node.js (npx), `pip install "mcp>=1.24,<2"`  (mcp 2.x is currently not compatible with ADK)
Expose only read tools with tool_filter (least privilege).
"""
import os
from pathlib import Path

from google.adk import Agent
from google.adk.tools.mcp_tool import McpToolset, StdioConnectionParams
from mcp import StdioServerParameters

REPORTS_DIR = str((Path(__file__).resolve().parents[1] / "data" / "reports"))

fs_tools = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="npx.cmd" if os.name == "nt" else "npx",
            args=["-y", "@modelcontextprotocol/server-filesystem", REPORTS_DIR],
        ),
        timeout=30,
    ),
    tool_filter=["read_text_file", "read_file", "list_directory"],  # least privilege
)

root_agent = Agent(
    name="file_assistant",
    model=os.getenv("ADK_MODEL", "gemini-3.8-flash"),
    instruction=f"Answer by reading only files in the {REPORTS_DIR} folder. First check the listing with list_directory.",
    tools=[fs_tools],
)

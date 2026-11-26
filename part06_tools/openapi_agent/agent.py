"""Lecture Notes Part 6, slide 81: OpenAPI Toolset and authentication — an internal REST API as tools.

The operationId (get_leave_balance, list_holidays) becomes the tool name.
The API key is not hard-coded; it is read from an environment variable (production: Secret Manager) and attached as a header.

First run the mock server: python openapi_agent/hr_mock_server.py
"""
import os
from pathlib import Path

from google.adk import Agent
from google.adk.tools.openapi_tool import OpenAPIToolset

spec = (Path(__file__).parent / "hr_api.yaml").read_text(encoding="utf-8")

hr_tools = OpenAPIToolset(
    spec_str=spec,
    spec_str_type="yaml",
    header_provider=lambda ctx: {"X-API-Key": os.getenv("HR_API_KEY", "demo-hr-key")},
)

root_agent = Agent(
    name="hr_bot",
    model=os.getenv("ADK_MODEL", "gemini-3.8-flash"),
    tools=[hr_tools],
    instruction="Look up remaining leave days only via the HR API (get_leave_balance). For holidays, use list_holidays.",
)

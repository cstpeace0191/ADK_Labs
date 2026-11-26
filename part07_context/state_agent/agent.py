"""Lecture Notes Part 7, slide 85: State prefixes and how to read and write them.

prefix | scope
(none) | current session                   e.g. draft, visits
user:  | all sessions of the same user     e.g. user:name
app:   | all users of the app              e.g. app:notice
temp:  | current invocation (turn) only    e.g. temp:raw
"""
import os

from google.adk import Agent
from google.adk.tools import ToolContext


def remember_name(name: str, tool_context: ToolContext) -> dict:
    """Remembers the user's name (user scope → visible in other sessions of the same user too).

    Args:
        name: User name
    """
    tool_context.state["user:name"] = name
    return {"status": "success"}


def count_visit(tool_context: ToolContext) -> dict:
    """Increments this session's visit count by 1 and also records a per-turn temporary value (temp:)."""
    n = tool_context.state.get("visits", 0) + 1
    tool_context.state["visits"] = n                # session scope
    tool_context.state["temp:last_tool"] = "count"  # this turn only
    return {"status": "success", "visits": n, "notice": tool_context.state.get("app:notice")}


root_agent = Agent(
    name="state_agent",
    model=os.getenv("ADK_MODEL", "gemini-3.8-flash"),
    instruction="""
    User name: {user:name?}
    Notice: {app:notice?}
    - When the user tells you their name, call remember_name.
    - Call count_visit once on every request and tell the user the visit count.
    - If there is a notice, mention it briefly in the first response.
    """,
    tools=[remember_name, count_visit],
    output_key="last_reply",  # write ①: the final response goes to state["last_reply"]
)

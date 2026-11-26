"""Lecture Notes Part 6, slide 79: Built-in tools and AgentTool — wrapping search/code-execution agents as tools.

google_search · BuiltInCodeExecutor are Gemini-only built-in tools and are hard to mix with other tools
in one agent → make a dedicated agent for each and wrap it with AgentTool so the parent calls it like a function.
"""
import os

from google.adk import Agent
from google.adk.code_executors import BuiltInCodeExecutor
from google.adk.tools import google_search
from google.adk.tools.agent_tool import AgentTool

# adk web/run puts the part06_tools folder on sys.path, so sibling agent packages are imported directly
from shop_agent.agent import add_to_cart, list_products

MODEL = os.getenv("ADK_MODEL", "gemini-3.8-flash")

search_agent = Agent(
    name="searcher",
    model=MODEL,
    description="Finds facts with web search and summarizes them with sources.",
    instruction="Find facts with web search and summarize them with sources.",
    tools=[google_search],
)

coder = Agent(
    name="calculator",
    model=MODEL,
    description="Runs Python code to produce exact calculation results.",
    instruction="For calculations, always write and run code to answer.",
    code_executor=BuiltInCodeExecutor(),
)

root_agent = Agent(
    name="analyst",
    model=MODEL,
    instruction="Handle facts with searcher and calculations with calculator. "
                "For requests to add products, use list_products/add_to_cart.",
    tools=[AgentTool(agent=search_agent), AgentTool(agent=coder),
           list_products, add_to_cart],
)

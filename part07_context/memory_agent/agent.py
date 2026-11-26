"""Lecture Notes Part 7, slide 87: Memory — preload_memory / load_memory.

preload_memory: automatically searches long-term memory every turn and puts it into the prompt.
load_memory   : the model searches with a tool when it needs to.
"""
import os

from google.adk import Agent
from google.adk.tools import load_memory, preload_memory

root_agent = Agent(
    name="memory_agent",
    model=os.getenv("ADK_MODEL", "gemini-3.8-flash"),
    instruction="Answer using facts learned from the user's past conversations (preferences, schedules, etc.). "
                "If it's not in memory, search once more with load_memory; if still not found, say you don't know.",
    tools=[preload_memory, load_memory],
)

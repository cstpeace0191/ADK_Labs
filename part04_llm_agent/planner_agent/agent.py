"""Lecture Notes Part 4, slide 55: Planner = the model's thinking settings (not a planning engine).

- BuiltInPlanner : configures the model's thinking feature (only one of thinking_level or thinking_budget)
- PlanReActPlanner: prompts the model to output /*PLANNING*/ /*ACTION*/ tags
"""
import os

from google.adk import Agent
from google.adk.planners import BuiltInPlanner, PlanReActPlanner
from google.genai import types

MODEL = os.getenv("ADK_MODEL", "gemini-3.8-flash")

thinking_agent = Agent(
    name="thinker",
    model=MODEL,
    instruction="Think step by step, then answer concisely with only the conclusion.",
    planner=BuiltInPlanner(
        thinking_config=types.ThinkingConfig(
            include_thoughts=True,
            thinking_level="low",  # minimal | low | medium | high  (do not use together with thinking_budget)
        )),
)

react_agent = Agent(
    name="reactor",
    model=MODEL,
    instruction="Make a plan, then answer.",
    planner=PlanReActPlanner(),
)

# adk web exposes thinker by default
root_agent = thinking_agent
#root_agent = react_agent

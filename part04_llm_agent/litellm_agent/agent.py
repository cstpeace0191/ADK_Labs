"""Lecture Notes Part 4, slide 54: Model choice — Gemini by default, other providers via LiteLLM.

If ANTHROPIC_API_KEY is set, a Claude model is used; otherwise it falls back to Gemini.
"""
import os

from google.adk import Agent

if os.getenv("ANTHROPIC_API_KEY"):
    print("ANTHROPIC_API_KEY environment variable is set; using LiteLLM.")
    from google.adk.models.lite_llm import LiteLlm

    model = LiteLlm(model=os.getenv("LITELLM_MODEL", "anthropic/claude-sonnet-5-5"))
else:
    model = os.getenv("ADK_MODEL", "gemini-3.8-flash")

root_agent = Agent(
    name="multi_model_agent",
    model=model,
    instruction="Introduce in one sentence which model you are running on, then answer the question.",
)

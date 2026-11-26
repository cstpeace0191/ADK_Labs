"""Lecture Notes Part 8, slide 93: 1.x Workflow Agents — Sequential · Parallel · Loop.

Passing values: each agent's output_key → {key} in the next instruction
(you should be able to read 1.x code, but write new code with Part 9 Graph Workflow (lab part09))
"""
import os

from google.adk import Agent
from google.adk.agents import LoopAgent, ParallelAgent, SequentialAgent
from google.adk.tools import ToolContext

MODEL = os.getenv("ADK_MODEL", "gemini-3.8-flash")

news_agent = Agent(
    name="news_agent", model=MODEL,
    instruction="Write 3 recent industry trends on the user's topic as bullets (hypothetical examples allowed).",
    output_key="news")

paper_agent = Agent(
    name="paper_agent", model=MODEL,
    instruction="Write 3 representative research directions on the user's topic as bullets.",
    output_key="papers")

research = ParallelAgent(name="research", sub_agents=[news_agent, paper_agent])  # concurrently

draft_agent = Agent(
    name="draft_agent", model=MODEL,
    instruction="Write a 5-sentence draft report from the following material.\nTrends:\n{news}\nResearch:\n{papers}",
    output_key="draft")


def exit_loop(tool_context: ToolContext) -> dict:
    """Call this when the draft is good enough to end the refinement loop."""
    tool_context.actions.escalate = True
    return {"status": "approved"}


critic_agent = Agent(
    name="critic_agent", model=MODEL,
    instruction="Draft:\n{draft}\n\nIf it has 5 sentences and reflects both the trends and the research, call exit_loop. "
                "Otherwise, write what to fix in one sentence.",
    tools=[exit_loop],
    output_key="critique")

writer_agent = Agent(
    name="writer_agent", model=MODEL,
    instruction="Draft:\n{draft}\nFeedback:\n{critique?}\nRewrite the entire draft reflecting the feedback.",
    output_key="draft")

refine = LoopAgent(name="refine", max_iterations=3,
                   sub_agents=[critic_agent, writer_agent])  # repeats

root_agent = SequentialAgent(name="report_pipeline",
                             sub_agents=[research, draft_agent, refine])  # in order

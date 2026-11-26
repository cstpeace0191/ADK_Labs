"""Lecture Notes Part 4, slide 53: Structured output with output_schema and output_key."""
import os

from google.adk import Agent
from pydantic import BaseModel, Field


class Review(BaseModel):
    score: int = Field(description="Score from 1 to 5")
    summary: str
    risks: list[str]


root_agent = Agent(
    name="code_reviewer",
    model=os.getenv("ADK_MODEL", "gemini-3.8-flash"),
    description="Returns the code review result as JSON.",
    instruction="Review the input code and answer only in JSON.",
    output_schema=Review,  # enforce the response format (this agent uses no tools)
    output_key="review",   # saved to state["review"]
)

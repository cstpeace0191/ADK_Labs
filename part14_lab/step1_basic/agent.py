"""Lab step 1: a basic Agent (adk create → instruction → gemini-flash-latest)."""
import os

from google.adk import Agent

root_agent = Agent(
    name="academic_basic",
    model=os.getenv("ADK_MODEL", "gemini-3.8-flash"),
    description="A basic agent that answers university academic inquiries",
    instruction="""
    You are a counselor at the university's Academic Support Center.
    1) Restate the question in one sentence.
    2) Briefly explain general rules on the academic calendar, course registration, and grades.
    3) For information that requires a lookup, such as personal grades or enrollment history, say 'The lookup feature is not available yet.'
    4) If you don't know, say so and refer the student to the Academic Support Center (02-000-0000).
    """,
)

"""Lecture Notes Part 4, slide 52: Instruction design and State template injection.

{course}     : the course value in session State (error if missing → always put it in the initial State)
{user:name?} : a user-scoped key; the trailing `?` makes it empty if missing
"""
import os

from google.adk import Agent

root_agent = Agent(
    name="tutor",
    model=os.getenv("ADK_MODEL", "gemini-3.8-flash"),
    description="Course teaching assistant agent",
    instruction="""
    You are the teaching assistant for the {course} course.
    Student name: {user:name?}
    1) First, restate the question in one sentence.
    2) Answer in the order: concept → example → check question.
    3) If you don't know, say you don't know.
    If a student name is given, address the student by name politely.
    """,
)

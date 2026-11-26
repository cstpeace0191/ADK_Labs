"""Lecture Notes Part 9, slide 102: Code ③ Fan-out and JoinNode fan-in (no LLM).

("START", (a, b), join) : runs a and b in parallel → JoinNode merges them into a {node_name: result} dict.
"""
from google.adk import Event, Workflow
from google.adk.workflow import JoinNode


def a(node_input):
    return "A"


def b(node_input):
    return "B"


join = JoinNode(name="join")


def final(node_input):
    return Event(message=f"joined={node_input}")


root_agent = Workflow(name="fan", edges=[
    ("START", (a, b), join),
    (join, final),
])

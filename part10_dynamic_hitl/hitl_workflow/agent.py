"""Lecture Notes Part 10, slide 110: Human-in-the-Loop — RequestInput (two-node form, no LLM).

When ask yields a RequestInput, execution pauses,
and when a human sends a response, that value becomes the node_input of the next node (double).
"""
from google.adk import Event, Workflow
from google.adk.events import RequestInput


def ask():  # human input node
    yield RequestInput(message="Enter a number:")


def double(node_input):  # the response arrives as node_input
    try:
        return Event(message=f"{node_input} x 2 = {float(node_input) * 2:g}")
    except (TypeError, ValueError):
        return Event(message=f"Not a number: {node_input!r}")


root_agent = Workflow(name="hitl", edges=[("START", ask, double)])

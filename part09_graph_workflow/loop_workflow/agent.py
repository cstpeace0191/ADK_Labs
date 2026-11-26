"""Lecture Notes Part 9, slide 103: Code ④ back-edge loop (generate → evaluate → revise, no LLM).

Cycles have no automatic limit → an exit condition (critic's DONE route) is required.
"""
from google.adk import Event, Workflow


def seed(node_input):
    return {"n": 0}


def critic(node_input):
    return Event(
        route="DONE" if node_input["n"] >= 3 else "REVISE",
        output=node_input)


def refine(node_input):
    return {"n": node_input["n"] + 1}


def done(node_input):
    return f"finished after {node_input['n']} revisions"


root_agent = Workflow(name="loop_workflow", edges=[
    ("START", seed, critic),
    (critic, {"REVISE": refine, "DONE": done}),
    (refine, critic),  # back-edge
])

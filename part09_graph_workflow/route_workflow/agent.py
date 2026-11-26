"""Lecture Notes Part 9, slide 101: Code ② branching with Route (no LLM, zero cost).

Input "42"  → auto-approved $42
Input "250" → needs review $250
"""
from google.adk import Event, Workflow


def parse(node_input: str):
    return {"amount": int(node_input)}


def route_by_amount(node_input: dict):
    route = "AUTO" if node_input["amount"] < 100 else "REVIEW"
    return Event(output=node_input, route=route)


def auto_approve(node_input: dict):
    return Event(message=f"auto-approved ${node_input['amount']}")


def review(node_input: dict):
    return Event(message=f"needs review ${node_input['amount']}")


root_agent = Workflow(name="routing", edges=[
    ("START", parse, route_by_amount),
    (route_by_amount, {"AUTO": auto_approve, "REVIEW": review}),
])

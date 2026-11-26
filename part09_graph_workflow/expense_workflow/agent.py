"""Lecture Notes Part 9, slide 105: Case ② ambient-expense-agent (event → code branch → LLM → approval).

START → parse_expense_email → route_by_amount ─ AUTO_APPROVE (under $100) → auto_approve
                                               └ NEEDS_REVIEW → review_agent(LLM) → request_approval(human) → process_decision

Example input (text imitating a Pub/Sub message body):
  "from: kim@corp.com amount: 42 category: meal desc: team lunch"
  "from: lee@corp.com amount: 780 category: travel desc: Busan business trip KTX+hotel"
Without a Gemini key, review_agent is replaced by a rule-based function.
"""
import os
import re

from google.adk import Agent, Event, Workflow
from google.adk.events import RequestInput

MODEL = os.getenv("ADK_MODEL", "gemini-3.8-flash")
_KEY = os.getenv("GOOGLE_API_KEY", "")
USE_LLM = (bool(_KEY) and not _KEY.startswith("<")) or \
    os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "").upper() == "TRUE"


def parse_expense_email(node_input: str):
    def grab(key, default=""):
        m = re.search(rf"{key}:\s*(.+?)(?=\s+\w+:|$)", node_input)
        return m.group(1).strip() if m else default
    return {"sender": grab("from"), "amount": float(grab("amount", "0")),
            "category": grab("category", "etc"), "desc": grab("desc")}


def route_by_amount(node_input: dict):
    route = "AUTO_APPROVE" if node_input["amount"] < 100 else "NEEDS_REVIEW"
    return Event(output=node_input, route=route)


def auto_approve(node_input: dict):  # easy cases make no model call → zero cost
    return Event(message=f"✅ Auto-approved: {node_input['sender']} ${node_input['amount']:.0f} ({node_input['category']})")


if USE_LLM:
    review_agent = Agent(
        name="review_agent", model=MODEL, mode="single_turn",
        instruction="Review the submitted expense claim against company policy (meals $50 per person, business-trip lodging capped at $200 per night) "
                    "and summarize risks and a recommendation (approve/hold) in 3 lines or fewer.")
else:
    def review_agent(node_input: dict):
        risk = "may exceed the business-trip cap" if node_input["amount"] > 500 else "nothing unusual"
        return f"Review summary: {node_input['category']} ${node_input['amount']:.0f}, {risk}"


def request_approval(node_input: str):
    yield RequestInput(message=f"Manager approval is required.\n{node_input}\nEnter yes to approve, otherwise no:",
                       payload={"review": node_input})


def process_decision(node_input):
    text = str(node_input.get("result", node_input) if isinstance(node_input, dict) else node_input)
    approved = text.strip().lower() in ("yes", "y", "approve", "true")
    return Event(message="✅ Approved by manager" if approved else "❌ Rejected by manager")


root_agent = Workflow(
    name="expense_processor",
    edges=[
        ("START", parse_expense_email, route_by_amount),
        (route_by_amount, {"AUTO_APPROVE": auto_approve,
                           "NEEDS_REVIEW": review_agent}),
        (review_agent, request_approval, process_decision),
    ])

"""Lecture Notes Part 6, slide 82: Tools that need human confirmation — LongRunningFunctionTool.

The tool returns 'pending' immediately, and the approval result from an external system (a manager) is injected
later by sending a FunctionResponse with the same function_call id (see run_tools.py refund).
"""
import itertools
import os

from google.adk import Agent
from google.adk.tools import LongRunningFunctionTool

_ticket_seq = itertools.count(1)


def create_ticket(order_id: str, amount: int) -> str:
    return f"TICKET-{next(_ticket_seq):04d}"


def request_refund(order_id: str, amount: int) -> dict:
    """Creates a refund request and waits for manager approval.

    Args:
        order_id: Order number (e.g. "ORD-1001")
        amount: Refund amount (KRW)
    """
    ticket = create_ticket(order_id, amount)
    return {"status": "pending", "ticket": ticket, "order_id": order_id, "amount": amount}


refund_tool = LongRunningFunctionTool(func=request_refund)

root_agent = Agent(
    name="refund_agent",
    model=os.getenv("ADK_MODEL", "gemini-3.8-flash"),
    instruction="Submit refund requests with request_refund. If the result is pending, tell the user it is awaiting approval, "
                "and when the approval/rejection result arrives later, tell the user the result.",
    tools=[refund_tool],
)

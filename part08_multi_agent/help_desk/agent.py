"""Lecture Notes Part 8, slide 92: sub_agents and LLM delegation (transfer_to_agent).

The list of sub-agents + their descriptions is automatically included in the parent prompt, and
when the LLM calls transfer_to_agent(name), control of the conversation passes to the sub-agent (chat mode).
"""
import os

from google.adk import Agent

MODEL = os.getenv("ADK_MODEL", "gemini-3.8-flash")


def lookup_invoice(invoice_id: str) -> dict:
    """Looks up the status of an invoice.

    Args:
        invoice_id: Invoice number (e.g. "INV-2026-001")
    """
    db = {"INV-2026-001": {"amount": 59000, "status": "payment failed", "reason": "card limit exceeded"},
          "INV-2026-002": {"amount": 12000, "status": "paid"}}
    if invoice_id in db:
        return {"status": "success", "invoice": db[invoice_id]}
    return {"status": "error", "error_message": f"{invoice_id} not found"}


billing = Agent(
    name="billing_agent", model=MODEL,
    description="Handles invoice, payment failure, and refund inquiries.",
    instruction="Answer only payment-related questions. If there is an invoice number, look it up with lookup_invoice. "
                "If the question is unrelated to payments, send it back to help_desk.",
    tools=[lookup_invoice],
)

tech = Agent(
    name="tech_agent", model=MODEL,
    description="Handles technical issues such as login errors and app bugs.",
    instruction="First ask for the steps to reproduce, then suggest a solution. If it is not a technical issue, send it back to help_desk.",
)

root_agent = Agent(
    name="help_desk", model=MODEL,
    instruction="Classify the request and hand it to the most suitable agent. Answer general greetings yourself.",
    sub_agents=[billing, tech],
)

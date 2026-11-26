"""Lecture Notes Part 9, slide 104: Case ① refund processing graph (a reconstruction of a Google Cloud blog pattern).

START → (fetch_order, fetch_payment, fetch_history) parallel lookups → join_case → route_refund
route_refund ─ AUTO_APPROVE  → approve_notice (Agent: writes the notice)
             ├ MANUAL_REVIEW → escalate_to_human (RequestInput: human approval) → APPROVE/DENY
             └ DENY          → denial_notice  (Agent: writes the notice)

Design lessons: lookups in parallel, rules in code, the model only for writing text, a human when in doubt.
Without a Gemini key, the notice nodes are replaced by template functions, so the whole graph can be practiced offline.
Example input: ORD-1 (small amount · auto-approve) / ORD-2 (large amount · human review) / ORD-3 (too many refunds · deny)
"""
import os

from google.adk import Agent, Context, Event, Workflow
from google.adk.events import RequestInput
from google.adk.workflow import JoinNode, node
from pydantic import BaseModel

MODEL = os.getenv("ADK_MODEL", "gemini-3.8-flash")
_KEY = os.getenv("GOOGLE_API_KEY", "")
USE_LLM = (bool(_KEY) and not _KEY.startswith("<")) or \
    os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "").upper() == "TRUE"

ORDERS = {"ORD-1": {"item": "Wireless Mouse", "amount": 25000, "days_since": 3},
          "ORD-2": {"item": "Laptop", "amount": 1890000, "days_since": 10},
          "ORD-3": {"item": "Keyboard", "amount": 89000, "days_since": 5}}
PAYMENTS = {"ORD-1": "card", "ORD-2": "card", "ORD-3": "bank"}
HISTORY = {"ORD-1": 0, "ORD-2": 1, "ORD-3": 4}  # number of refunds in the last 90 days


# ── Parallel lookups (function nodes)
def fetch_order(node_input: str):
    oid = node_input.strip()
    return {"order_id": oid, **ORDERS.get(oid, {"item": "?", "amount": 0, "days_since": 999})}


def fetch_payment(node_input: str):
    return {"method": PAYMENTS.get(node_input.strip(), "unknown")}


def fetch_history(node_input: str):
    return {"refunds_90d": HISTORY.get(node_input.strip(), 0)}


join_case = JoinNode(name="join_case")


# ── Rule router (zero LLM cost)
def route_refund(node_input: dict):
    case = {**node_input["fetch_order"], **node_input["fetch_payment"], **node_input["fetch_history"]}
    if case["refunds_90d"] >= 3 or case["days_since"] > 30:
        route = "DENY"
    elif case["amount"] <= 100000:
        route = "AUTO_APPROVE"
    else:
        route = "MANUAL_REVIEW"
    return Event(output=case, route=route)


# ── Human approval gate (Part 10 slide 111 pattern)
class Decision(BaseModel):
    approve: bool
    note: str = ""


@node(rerun_on_resume=True)
async def escalate_to_human(ctx: Context, node_input: dict):
    answer = ctx.resume_inputs.get("refund_review")
    if answer is None:  # first run: ask and pause
        yield RequestInput(interrupt_id="refund_review",
                           message="This is a high-value refund. Approve it? (approve: true/false, note)",
                           payload=node_input, response_schema=Decision)
        return
    yield Event(output={**node_input, "note": answer.get("note", "")},
                route="APPROVE" if answer.get("approve") else "DENY")


# ── Writing the notice: LLM node or template
if USE_LLM:
    approve_notice = Agent(
        name="approve_notice", model=MODEL, mode="single_turn",
        instruction="Using the given refund case information, politely write a 3-sentence refund approval notice to the customer.")
    denial_notice = Agent(
        name="denial_notice", model=MODEL, mode="single_turn",
        instruction="Using the given refund case information, politely write a 3-sentence refund denial notice, including the reason.")
else:
    def approve_notice(node_input: dict):
        return Event(message=f"[Approved] The refund of {node_input['amount']:,} KRW for {node_input['order_id']} {node_input['item']} "
                             f"has been approved. {node_input.get('note', '')}")

    def denial_notice(node_input: dict):
        return Event(message=f"[Denied] The refund for {node_input['order_id']} has been denied "
                             f"({node_input['refunds_90d']} recent refunds, {node_input['days_since']} days since purchase). "
                             f"{node_input.get('note', '')}")

root_agent = Workflow(name="refund_workflow", edges=[
    ("START", (fetch_order, fetch_payment, fetch_history), join_case, route_refund),
    (route_refund, {"AUTO_APPROVE": approve_notice,
                    "MANUAL_REVIEW": escalate_to_human,
                    "DENY": denial_notice}),
    (escalate_to_human, {"APPROVE": approve_notice, "DENY": denial_notice}),
])

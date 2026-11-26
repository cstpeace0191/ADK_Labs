"""Lecture Notes Part 10, slide 111: Approval gate pattern — re-runnable RequestInput + routing on a structured response (no LLM).

A node with @node(rerun_on_resume=True) runs again from the start on resume,
and reads the human response from ctx.resume_inputs[interrupt_id].
Audit log: the approval record is kept in state["audit_log"].
"""
from datetime import datetime

from google.adk import Context, Event, Workflow
from google.adk.events import RequestInput
from google.adk.workflow import node
from pydantic import BaseModel


class Decision(BaseModel):
    approve: bool
    note: str = ""


def load_refund(node_input: str):
    return {"order_id": node_input.strip(), "amount": 450000, "policy_flags": ["25 days since purchase", "opened item"]}


@node(rerun_on_resume=True)
async def escalate_to_human(ctx: Context, node_input: dict):
    answer = ctx.resume_inputs.get("refund_review")
    if answer is None:  # first run: ask and pause
        yield RequestInput(interrupt_id="refund_review",
                           message="Approve the refund?",
                           payload=node_input,  # basis for the decision (order · policy violations)
                           response_schema=Decision)
        return
    decision = Decision.model_validate(answer)
    ctx.state["audit_log"] = ctx.state.get("audit_log", []) + [{
        "order_id": node_input["order_id"], "approve": decision.approve,
        "note": decision.note, "at": datetime.now().isoformat(timespec="seconds")}]
    yield Event(output={**node_input, "note": decision.note},
                route="APPROVE" if decision.approve else "DENY")


def approved(node_input: dict):
    return Event(message=f"Refund approved: {node_input['order_id']} {node_input['amount']:,} KRW ({node_input['note']})")


def denied(node_input: dict):
    return Event(message=f"Refund denied: {node_input['order_id']} ({node_input['note']})")


root_agent = Workflow(name="approval_gate", edges=[
    ("START", load_refund, escalate_to_human),
    (escalate_to_human, {"APPROVE": approved, "DENY": denied}),
])

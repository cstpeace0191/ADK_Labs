"""Lab step 5: HITL + Retry — course drops require RequestInput approval; RetryConfig on the external academic API.

Adds a DROP route to the step 4 graph:
classify_intent ─ DROP → fetch_registrar(Retry) → confirm_drop(RequestInput) ─ CONFIRM → apply_drop
                                                                              └ CANCEL  → drop_cancelled
The hard-to-undo write (apply_drop) is placed in a node 'after' human approval to prevent duplicate execution on retry/resume.
"""
import random

from google.adk import Context, Event, Workflow
from google.adk.events import RequestInput
from google.adk.workflow import RetryConfig, node
from pydantic import BaseModel
from step2_tools.agent import COURSES, ENROLLMENTS
from step4_workflow import agent as step4

FLAKY_RATE = 0.5  # probability of a transient external API error (lab only)
_rng = random.Random(7)


class RegistrarUnavailable(ConnectionError):
    pass


def _call_registrar(student_id: str, code: str) -> dict:
    if _rng.random() < FLAKY_RATE:
        raise RegistrarUnavailable("Academic API temporarily unavailable")
    enrolled = code in ENROLLMENTS.get(student_id, [])
    return {"code": code, "title": COURSES.get(code, {}).get("title", "?"), "enrolled": enrolled,
            "refund_rate": "100%" if enrolled else "-", "deadline": "2026-11-20"}


@node(retry_config=RetryConfig(max_attempts=5, initial_delay=0.2, jitter=0,
                               exceptions=[RegistrarUnavailable]),
      timeout=5.0)
def fetch_registrar(ctx: Context, node_input: dict):
    import re
    sid = ctx.state.get("user:student_id")
    m = re.search(r"[A-Za-z]{2}\d{3}", node_input["text"])
    if not m:
        return {"error": "Please include the course code to drop (e.g. drop MA110)"}
    return _call_registrar(sid, m.group(0).upper())


class DropDecision(BaseModel):
    confirm: bool
    reason: str = ""


@node(rerun_on_resume=True)
async def confirm_drop(ctx: Context, node_input: dict):
    if node_input.get("error") or not node_input.get("enrolled"):
        yield Event(output={**node_input, "reason": node_input.get("error", "not an enrolled course")},
                    route="CANCEL")
        return
    answer = ctx.resume_inputs.get("drop_confirm")
    if answer is None:
        yield RequestInput(interrupt_id="drop_confirm",
                           message=f"Drop {node_input['code']} {node_input['title']}? "
                                   f"(deadline {node_input['deadline']}, refund {node_input['refund_rate']})",
                           payload=node_input, response_schema=DropDecision)
        return
    d = DropDecision.model_validate(answer)
    yield Event(output={**node_input, "reason": d.reason}, route="CONFIRM" if d.confirm else "CANCEL")


def apply_drop(ctx: Context, node_input: dict):
    sid = ctx.state.get("user:student_id")
    ENROLLMENTS[sid] = [c for c in ENROLLMENTS.get(sid, []) if c != node_input["code"]]  # mock DB write
    ctx.state["drop_log"] = ctx.state.get("drop_log", []) + [node_input["code"]]
    return Event(message=f"✅ Dropped {node_input['code']} {node_input['title']}. "
                         f"Remaining courses: {', '.join(ENROLLMENTS[sid]) or 'none'}")


def drop_cancelled(node_input: dict):
    return Event(message=f"The course drop was not processed. ({node_input.get('reason') or 'cancelled by user'})")


# Put DROP first so that it is checked before ENROLL ('my courses', etc.)
KEYWORDS = {"DROP": ["drop", "withdraw from", "cancel enrollment"], **step4.INTENT_KEYWORDS}

root_agent = Workflow(name="academic_hitl", edges=step4.build_edges(KEYWORDS, {"DROP": fetch_registrar}) + [
    (fetch_registrar, confirm_drop),
    (confirm_drop, {"CONFIRM": apply_drop, "CANCEL": drop_cancelled}),
])

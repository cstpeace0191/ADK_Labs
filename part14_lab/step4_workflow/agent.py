"""Lab step 4: Workflow 2.0 — intent classification Route → grades / course registration / general inquiries.

START → guard_input → classify_intent ─ GRADE  → grade_lookup
                                        ├ ENROLL → enrollment_info
                                        ├ BLOCK  → blocked
                                        └ GENERAL→ general_answer (Agent; a template if there is no key)

Rules go in code (keyword classification = zero LLM cost); only judgment and wording go to the LLM.
The student ID is bound from user:student_id in the session State to a function node parameter
(parameter names other than node_input are bound from ctx.state — Part 9 slide 100).
"""
import os
import re

from google.adk import Agent, Context, Event, Workflow
from step2_tools.agent import COURSES, ENROLLMENTS, GRADES
from step3_callback.guardrails import detect_pii

MODEL = os.getenv("ADK_MODEL", "gemini-3.8-flash")
_KEY = os.getenv("GOOGLE_API_KEY", "")
USE_LLM = (bool(_KEY) and not _KEY.startswith("<")) or \
    os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "").upper() == "TRUE"

INTENT_KEYWORDS = {
    "GRADE": ["grade", "gpa", "transcript", "score"],
    "ENROLL": ["enroll", "registration", "my courses", "timetable", "courses i'm taking", "class schedule"],
}


def guard_input(node_input: str):
    found = detect_pii(node_input)
    return {"text": node_input, "pii": found}


def make_classifier(keywords: dict[str, list[str]]):
    """Builds a function node that picks a route by keyword rules (earlier intents take priority; case-insensitive)."""
    def classify_intent(node_input: dict):
        if node_input["pii"]:
            return Event(output=node_input, route="BLOCK")
        text = node_input["text"].lower()
        for intent, kws in keywords.items():
            if any(k in text for k in kws):
                return Event(output=node_input, route=intent)
        return Event(output=node_input, route="GENERAL")
    return classify_intent


def blocked(node_input: dict):
    return Event(message=f"Do not enter personal information ({', '.join(node_input['pii'])}).")


def grade_lookup(ctx: Context, node_input: dict):
    sid = ctx.state.get("user:student_id")
    m = re.search(r"[A-Za-z]{2}\d{3}", node_input["text"])
    grades = GRADES.get(sid, {})
    if m:
        code = m.group(0).upper()
        g = grades.get(code)
        msg = f"{code} {COURSES.get(code, {}).get('title', '')} grade: {g}" if g else f"No grade for {code}."
    else:
        msg = "Grades: " + (", ".join(f"{c}({COURSES[c]['title']}) {g}" for c, g in grades.items()) or "none")
    return Event(message=msg)


def enrollment_info(ctx: Context, node_input: dict):
    sid = ctx.state.get("user:student_id")
    codes = ENROLLMENTS.get(sid, [])
    total = sum(COURSES[c]["credits"] for c in codes)
    lines = ", ".join(f"{c} {COURSES[c]['title']}" for c in codes)
    return Event(message=f"Courses this semester ({total} credits): {lines}")


if USE_LLM:
    general_answer = Agent(
        name="general_answer", model=MODEL, mode="single_turn",
        instruction="You are a counselor at the Academic Support Center. Answer the question in the input's text field in 3 sentences or fewer from the perspective of general academic rules. "
                    "If you don't know, refer the student to the Academic Support Center (02-000-0000).")
else:
    def general_answer(node_input: dict):
        return Event(message=f"[General inquiry received] '{node_input['text']}' — please contact the Academic Support Center (02-000-0000).")


def build_edges(keywords: dict[str, list[str]] | None = None, extra_routes: dict | None = None):
    """Builds the edges with a function so that step 5 can reuse them with an added intent and route."""
    classify_intent = make_classifier(keywords or INTENT_KEYWORDS)
    routes = {"GRADE": grade_lookup, "ENROLL": enrollment_info,
              "BLOCK": blocked, "GENERAL": general_answer}
    routes.update(extra_routes or {})
    return [("START", guard_input, classify_intent), (classify_intent, routes)]


root_agent = Workflow(name="academic_workflow", edges=build_edges())

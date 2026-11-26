"""Lab step 2: Function Tools — enrolled-course lookup + saving State with ToolContext.

The student ID is not entered by the user. It is injected at login as user:student_id in the session State
(because the step 3 guardrail blocks entering a student ID at all).
"""
import os

from google.adk import Agent
from google.adk.tools import ToolContext

# ── Mock academic DB
COURSES = {
    "CS101": {"title": "Programming Fundamentals", "credits": 3},
    "AI201": {"title": "Agentic AI", "credits": 3},
    "MA110": {"title": "Linear Algebra", "credits": 3},
    "EN100": {"title": "College English", "credits": 2},
}
ENROLLMENTS = {"S001": ["CS101", "AI201", "MA110"], "S002": ["AI201", "EN100"]}
GRADES = {"S001": {"CS101": "A+", "MA110": "B0"}, "S002": {"EN100": "A0"}}


def _student(tool_context: ToolContext) -> str | None:
    return tool_context.state.get("user:student_id")


def list_my_courses(tool_context: ToolContext) -> dict:
    """Looks up the logged-in student's courses and total credits for this semester."""
    sid = _student(tool_context)
    if not sid:
        return {"status": "error", "error_message": "No login information"}
    codes = ENROLLMENTS.get(sid, [])
    courses = [{"code": c, **COURSES[c]} for c in codes]
    tool_context.state["last_courses"] = codes  # save to State → reused in later turns/nodes
    return {"status": "success", "courses": courses, "total_credits": sum(c["credits"] for c in courses)}


def get_grade(course_code: str, tool_context: ToolContext) -> dict:
    """Looks up the logged-in student's grade for a course.

    Args:
        course_code: Course code (e.g. "CS101")
    """
    sid = _student(tool_context)
    if not sid:
        return {"status": "error", "error_message": "No login information"}
    grade = GRADES.get(sid, {}).get(course_code.upper())
    if grade is None:
        return {"status": "error", "error_message": f"{course_code}: grade not entered yet or not enrolled"}
    return {"status": "success", "course": course_code.upper(), "grade": grade}


def search_course(keyword: str) -> dict:
    """Searches offered courses by course name or code.

    Args:
        keyword: Search term (e.g. "AI", "Linear")
    """
    hits = [{"code": c, **v} for c, v in COURSES.items() if keyword.lower() in (c + v["title"]).lower()]
    return {"status": "success", "results": hits}


root_agent = Agent(
    name="academic_tools",
    model=os.getenv("ADK_MODEL", "gemini-3.8-flash"),
    description="An academic counseling agent that can look up enrolled courses and grades",
    instruction="""
    You are a counselor at the university's Academic Support Center. Logged-in student: {user:name?}
    - My courses/credits → list_my_courses
    - Grade for a specific course → get_grade (if a course name is given, find the code with search_course first)
    - Finding offered courses → search_course
    - Never ask for the student ID (it is handled automatically from the login information).
    If a tool result's status is error, explain the error_message in plain words.
    """,
    tools=[list_my_courses, get_grade, search_course],
)

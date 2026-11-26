"""Lab step 3 guardrail: blocks input of personal information such as student IDs, resident registration numbers, and phone numbers."""
import re

from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmRequest, LlmResponse
from google.genai import types

PII_PATTERNS = {
    "resident registration number": re.compile(r"\d{6}-?[1-4]\d{6}"),
    "student ID": re.compile(r"(student\s*(?:id|number|no\.?)\s*(?:is|:)?\s*\d{6,10})|\b20\d{6}\b", re.I),
    "phone number": re.compile(r"01[016789]-?\d{3,4}-?\d{4}"),
    "password": re.compile(r"(password|passcode|passwd)\s*(?:is|:)?\s*\S+", re.I),
}


def detect_pii(text: str) -> list[str]:
    return [name for name, pat in PII_PATTERNS.items() if pat.search(text or "")]


def block_pii(callback_context: CallbackContext, llm_request: LlmRequest):
    """before_model_callback: if the last user message contains personal information, block it without calling the LLM."""
    last_user = next((c for c in reversed(llm_request.contents or []) if c.role == "user"), None)
    text = "".join(p.text or "" for p in (last_user.parts or [])) if last_user else ""
    found = detect_pii(text)
    if found:
        callback_context.state["pii_blocked"] = callback_context.state.get("pii_blocked", 0) + 1
        return LlmResponse(content=types.Content(role="model", parts=[types.Part(
            text=f"Do not enter personal information ({', '.join(found)}). Your student ID is verified automatically from your login information.")]))
    return None


def validate_course_code(tool, args, tool_context):
    """before_tool_callback: validates the course code format (e.g. CS101)."""
    code = args.get("course_code")
    if code is not None and not re.fullmatch(r"[A-Za-z]{2}\d{3}", code):
        return {"status": "error", "error_message": f"Invalid course code format: {code} (e.g. CS101)"}
    return None

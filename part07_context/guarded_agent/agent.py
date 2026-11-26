"""Lecture Notes Part 7, slides 88-89: Callback — blocked-word guardrail + tool argument validation + logging Plugin.

Rule: if a before_* callback returns a value, the original step (LLM call/tool run) is skipped. If None, it proceeds.
"""
import os

from google.adk import Agent
from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmRequest, LlmResponse
from google.adk.tools import ToolContext
from google.genai import types

BLOCK = ["resident registration number", "password"]


def add_to_cart(item_id: str, qty: int, tool_context: ToolContext) -> dict:
    """Adds a product to the cart.

    Args:
        item_id: Product ID (e.g. "SKU-123")
        qty: Quantity, 1 or more
    """
    cart = tool_context.state.get("cart", [])
    cart.append({"id": item_id, "qty": qty})
    tool_context.state["cart"] = cart
    return {"status": "success", "count": len(cart)}


# ── before_model_callback: prompt guardrail (blocks the LLM call itself)
def guard(callback_context: CallbackContext, llm_request: LlmRequest):
    last = llm_request.contents[-1] if llm_request.contents else None
    text = "".join(p.text or "" for p in (last.parts if last and last.parts else []))
    if any(w in text for w in BLOCK):
        callback_context.state["blocked_count"] = callback_context.state.get("blocked_count", 0) + 1
        return LlmResponse(content=types.Content(
            role="model", parts=[types.Part(text="Sensitive information cannot be processed.")]))
    return None  # pass


# ── before_tool_callback: argument validation/blocking (if a dict is returned, it becomes the tool result)
def check_args(tool, args, tool_context):
    if tool.name == "add_to_cart" and args.get("qty", 0) > 10:
        return {"status": "error", "error_message": "Maximum 10 items"}
    return None


# ── after_model_callback: response post-processing (phone number masking)
def mask_phone(callback_context: CallbackContext, llm_response: LlmResponse):
    import re
    if not (llm_response.content and llm_response.content.parts):
        return None
    changed = False
    for p in llm_response.content.parts:
        if p.text:
            new = re.sub(r"01[016789]-?\d{3,4}-?\d{4}", "010-****-****", p.text)
            changed |= new != p.text
            p.text = new
    return llm_response if changed else None


root_agent = Agent(
    name="guarded_agent",
    model=os.getenv("ADK_MODEL", "gemini-3.8-flash"),
    instruction="Shopping assistant. Handle requests to add products with add_to_cart and report the result as-is.",
    tools=[add_to_cart],
    before_model_callback=guard,
    before_tool_callback=check_args,
    after_model_callback=mask_phone,
)

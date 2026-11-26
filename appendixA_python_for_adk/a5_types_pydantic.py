"""Appendix A5 Type hints · Pydantic (Lecture Notes _20261111f slides 188–190) — runs without an LLM.

Run: python a5_types_pydantic.py [schema|pydantic|validate|typing|all]
  schema   : type hints · docstring → the function declaration the LLM sees (188, main text 77)
  pydantic : schema of a BaseModel argument ($defs · minimum) and dict → model conversion (189)
  validate : invalid arguments — by default the dict is passed as-is; with the experimental feature on, an error goes back to the LLM (189)
  typing   : reading ADK callback types (BeforeModelCallback) (190)

pydantic · validate run the Runner's real tool-call loop with a 'model that answers from a script'
(before_model_callback). Gemini is not called.
"""
import asyncio
import json
import logging
import sys
import typing
import warnings

import _path  # noqa: F401
from _helpers import run_turn, scripted_model, section
from common.config import MODEL
from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool
from pydantic import BaseModel, Field


# ---------------------------------------------------------------- schema (188)
def get_weather(city: str, unit: str = "celsius") -> dict:
    """Looks up the current weather of a city.

    Args:
      city: City name
      unit: Temperature unit
    """
    return {"status": "success", "city": city, "temp": 21, "unit": unit}


def declaration(func) -> dict:
    return FunctionTool(func)._get_declaration().model_dump(exclude_none=True)  # noqa: SLF001


def demo_schema() -> None:
    section("schema: type hints are the tool schema (slide 188)")
    print(json.dumps(declaration(get_weather), ensure_ascii=False, indent=2))
    print("  → name = function name, description = docstring, parameters = type hints; unit has a default so it is not in required")


# ---------------------------------------------------------------- pydantic (189)
class Order(BaseModel):
    item: str
    qty: int = Field(ge=1)


def place_order(order: Order) -> dict:
    """Places an order."""
    kind = type(order).__name__
    print(f"    [place_order] received argument type: {kind}")
    if not isinstance(order, Order):  # guard against conversion failure (the 'caution' on slide 189)
        return {"status": "error", "error_message": f"Invalid order format: {order}"}
    return {"status": "success", "qty": order.qty}


def order_agent(args: dict) -> LlmAgent:
    return LlmAgent(name="order_agent", model=MODEL, tools=[place_order],
                    before_model_callback=scripted_model([("place_order", args), "Order processing is complete."]))


async def demo_pydantic() -> None:
    section("pydantic: BaseModel argument → schema · conversion (slide 189)")
    params = declaration(place_order).get("parameters_json_schema")
    print("  schema $defs.Order:", json.dumps(params["$defs"]["Order"], ensure_ascii=False))
    await run_turn(order_agent({"order": {"item": "SKU-1", "qty": 2}}), "Order two SKU-1")


async def demo_validate() -> None:
    from google.adk.features import FeatureName, override_feature_enabled
    section("validate: invalid argument qty=0 (slide 189)")
    logging.getLogger("google_adk").setLevel(logging.ERROR)  # hide conversion-failure warning logs
    bad = {"order": {"item": "SKU-1", "qty": 0}}
    print("  ① default behavior: conversion fails → the original dict is passed to the function")
    await run_turn(order_agent(bad), "Order zero SKU-1")
    print("  ② FUNCTION_TOOL_ARG_VALIDATION on (ADK 2.14 experimental feature): returns an error to the LLM instead of calling the function")
    print("     (as an environment variable: ADK_ENABLE_FUNCTION_TOOL_ARG_VALIDATION=1)")
    warnings.filterwarnings("ignore", message=r"\[EXPERIMENTAL\]")
    override_feature_enabled(FeatureName.FUNCTION_TOOL_ARG_VALIDATION, True)
    try:
        await run_turn(order_agent(bad), "Order zero SKU-1")
    finally:
        override_feature_enabled(FeatureName.FUNCTION_TOOL_ARG_VALIDATION, False)


# ---------------------------------------------------------------- typing (190)
def demo_typing() -> None:
    from google.adk.agents import llm_agent
    section("typing: reading callback types in the ADK source (slide 190)")
    import re

    def short(t) -> str:  # 'google.adk.models.llm_response.LlmResponse' → 'LlmResponse'
        return re.sub(r"(?:[a-z_]+\.)+([A-Z]\w*)", r"\1", str(t)).replace("typing.", "")

    single = llm_agent._SingleBeforeModelCallback  # noqa: SLF001
    args, ret = typing.get_args(single)
    names = ", ".join(getattr(a, "__name__", short(a)) for a in args)
    print(f"  _SingleBeforeModelCallback = Callable[[{names}], {short(ret)}]")
    print(f"  BeforeModelCallback = Union[_SingleBeforeModelCallback, list[_SingleBeforeModelCallback]]"
          f"  (actual number of args: {len(typing.get_args(llm_agent.BeforeModelCallback))})")
    print("  → a function that takes (context, LlmRequest) and returns an LlmResponse or None;")
    print("    it can be sync or async (Awaitable), a single one or a list")
    print("  (in ADK 2.6.3 the first arg type is CallbackContext, in 2.14 it is Context — usage is the same)")


DEMOS = {"schema": demo_schema, "pydantic": demo_pydantic, "validate": demo_validate, "typing": demo_typing}


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    names = list(DEMOS) if which == "all" else [which]
    for n in names:
        if n not in DEMOS:
            sys.exit(f"Unknown item: {n} (available: {', '.join(DEMOS)}, all)")
        r = DEMOS[n]()
        if asyncio.iscoroutine(r):
            asyncio.run(r)


if __name__ == "__main__":
    main()

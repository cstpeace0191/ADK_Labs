"""Shared helpers for the Part 12 observability labs (all run without an LLM).

- install_telemetry · print_span_tree · to_openmetrics · fake_llm live in common/telemetry_util.py
  (Part 14 Lab step 7 uses the same tools).
- FakeLlm: a 'fake model' that answers from a script. It subclasses BaseLlm and takes the real model's place, so
  ADK's generate_content spans · token metrics are produced exactly as with the real Gemini.
  (The before_model_callback approach from Appendix A skips the model call, so such spans are not created.)
- weather_agent(): a lab agent with a single get_weather tool
- run_turn(): runs one turn with the Runner
"""
from __future__ import annotations


from common.telemetry_util import (fake_llm, install_telemetry, iter_metrics,  # noqa: F401
                                   print_span_tree, to_openmetrics, trace_ids)

APP = "obs_lab"
USER = "u1"


# --------------------------------------------------------------------------- fake model · agent
def get_weather(city: str) -> dict:
    """Returns the current weather of a city."""
    table = {"Seoul": ("Sunny", 21), "Busan": ("Cloudy", 19)}
    sky, temp = table.get(city, ("Unknown", None))
    if temp is None:
        return {"status": "error", "message": f"No weather information for {city}"}
    return {"status": "ok", "city": city, "sky": sky, "temp_c": temp}


def weather_agent(script: list | None = None, **kw):
    from google.adk.agents import LlmAgent
    script = script or [("get_weather", {"city": "Seoul"}), "Seoul is sunny and 21°C."]
    return LlmAgent(name="weather_agent", model=fake_llm(script),
                    instruction="When asked about the weather, check it with the get_weather tool and answer.",
                    tools=[get_weather], **kw)


async def run_turn(agent, text: str, *, runner=None, plugins=None, show: bool = True) -> str:
    from google.adk.runners import InMemoryRunner
    from google.genai import types
    runner = runner or InMemoryRunner(agent=agent, app_name=APP, plugins=plugins or [])
    session = await runner.session_service.create_session(app_name=APP, user_id=USER)
    final = ""
    msg = types.Content(role="user", parts=[types.Part(text=text)])
    if show:
        print(f"  [user] {text}")
    async for ev in runner.run_async(user_id=USER, session_id=session.id, new_message=msg):
        if ev.is_final_response() and ev.content and ev.content.parts:
            final = "".join(p.text or "" for p in ev.content.parts)
            if show:
                print(f"  [{ev.author}] {final}")
    return final


def section(title: str) -> None:
    print(f"\n=== {title} ===")

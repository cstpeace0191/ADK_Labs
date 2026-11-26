"""Lecture Notes Part 11, slide 116: Creating an evalset — built directly with ADK's EvalSet schema.

Each case = user question + expected tool trajectory (tool_uses) + expected final response.
Run: python make_evalset.py   →  weather_agent/weather.evalset.json
(You can also add a real session saved with adk run weather_agent --save_session as an evalset in the adk web Eval tab.)
"""
from pathlib import Path

from google.adk.evaluation.eval_case import EvalCase, IntermediateData, Invocation
from google.adk.evaluation.eval_set import EvalSet
from google.genai import types

CASES = [
    ("seoul", "Tell me the weather in Seoul", "Seoul", "Seoul is sunny, 18°C."),
    ("busan", "How's the weather in Busan?", "Busan", "Busan is cloudy, 20°C."),
    ("unknown", "Weather in Jeju?", "Jeju", "There is no weather information for Jeju."),
]


def text(role: str, t: str) -> types.Content:
    return types.Content(role=role, parts=[types.Part(text=t)])


def build() -> EvalSet:
    cases = []
    for cid, question, city, answer in CASES:
        inv = Invocation(
            invocation_id=f"inv-{cid}",
            user_content=text("user", question),
            final_response=text("model", answer),
            intermediate_data=IntermediateData(
                tool_uses=[types.FunctionCall(name="get_weather", args={"city": city})]),
        )
        cases.append(EvalCase(eval_id=cid, conversation=[inv],
                              session_input={"app_name": "weather_agent", "user_id": "eval_user", "state": {}}))
    return EvalSet(eval_set_id="weather", name="weather", description="Weather agent regression test",
                   eval_cases=cases)


if __name__ == "__main__":
    out = Path(__file__).parent / "weather_agent" / "weather.evalset.json"
    out.write_text(build().model_dump_json(indent=2, exclude_none=True, by_alias=True), encoding="utf-8")
    print("written:", out)

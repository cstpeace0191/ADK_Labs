"""Local LLM-as-judge: custom_response_quality in eval_config.yaml.

An instance contains prompt / response / reference / agent_data (the full trace).
Structured output (response_schema) enforces {"score", "explanation"} JSON to prevent parsing failures.
"""
import os
import threading
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

# agents-cli runs this file inside its own process → reads the lab root .env (key, ADK_MODEL) directly
load_dotenv(Path(__file__).resolve().parents[3] / ".env")

_local = threading.local()
JUDGE_MODEL = os.getenv("JUDGE_MODEL", os.getenv("ADK_MODEL", "gemini-3.8-flash"))


class _Verdict(BaseModel):
    score: int  # 1~5
    explanation: str


def _client() -> genai.Client:
    """Grading runs on multiple threads, so create one client per thread."""
    if getattr(_local, "client", None) is None:
        _local.client = genai.Client()
    return _local.client


def evaluate(instance):
    reference = instance.get("reference")
    rubric = "Score the agent's final response from 1 to 5 (5 is best) on accuracy, relevance, and clarity."
    if reference:
        rubric += " Deduct points if the facts contradict the expected answer below."
    prompt = (f"You are a QA evaluator grading AI assistant responses. {rubric}\n"
              f"User question: {instance.get('prompt', '')}\n"
              f"Final response: {instance.get('response', '')}\n")
    if reference:
        prompt += f"Expected answer: {reference}\n"
    prompt += f"Full trace: {instance.get('agent_data', '')}\n"

    resp = _client().models.generate_content(
        model=JUDGE_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0,  # grade deterministically
            response_mime_type="application/json",
            response_schema=_Verdict,
        ),
    )
    verdict = resp.parsed
    if verdict is None:
        return {"score": 0, "explanation": resp.text or ""}
    return {"score": max(1, min(5, verdict.score)), "explanation": verdict.explanation}

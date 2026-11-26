"""Lecture Notes Part 11, slide 116: A CI quality gate with AgentEvaluator in pytest (Gemini key required).

Run (from the part11_eval_deploy folder):  pytest -q tests
"""
import os
import sys
from pathlib import Path

import pytest
from dotenv import load_dotenv

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
load_dotenv(HERE.parent / ".env")

from google.adk.evaluation.agent_evaluator import AgentEvaluator  # noqa: E402

_key = os.getenv("GOOGLE_API_KEY", "")
needs_llm = pytest.mark.skipif(
    not ((_key and not _key.startswith("<")) or os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "").upper() == "TRUE"),
    reason="No Gemini credentials")


@needs_llm
@pytest.mark.asyncio
async def test_weather_evalset():
    await AgentEvaluator.evaluate(
        agent_module="weather_agent",
        eval_dataset_file_path_or_dir=str(HERE / "weather_agent" / "weather.evalset.json"),
        num_runs=1,
    )


def test_tool_unit():
    """Unit-tests the tool itself without an LLM."""
    from weather_agent.agent import get_weather
    assert get_weather("Seoul")["status"] == "success"
    assert get_weather("Jeju")["status"] == "error"

"""Unit tests: check the tool functions and agent configuration without an LLM (same role as agents-cli's tests/unit).

Runs in offline mode (AGENT_OFFLINE=1) so it passes regardless of network status.
Run: python -m pytest tests/unit -q
"""
import importlib

import pytest


@pytest.fixture(scope="module")
def agent_mod():
    import os

    os.environ["AGENT_OFFLINE"] = "1"
    import app.agent as m

    return importlib.reload(m)  # re-read the OFFLINE value


def test_root_agent_configuration(agent_mod):
    names = [t.__name__ for t in agent_mod.root_agent.tools]
    assert names == ["geocode", "get_weather", "get_current_time"]
    assert agent_mod.root_agent.name == "agents_cli_workflow"  # root_agent_name in the manifest
    assert agent_mod.app.name == "app"                          # app_name in the manifest


def test_geocode_known_city(agent_mod):
    res = agent_mod.geocode("Seoul")
    assert res["status"] == "success"
    assert isinstance(res["latitude"], float) and isinstance(res["longitude"], float)


def test_geocode_unknown_city(agent_mod):
    assert agent_mod.geocode("NoSuchCity123")["status"] == "error"


def test_get_weather_with_location(agent_mod):
    text = agent_mod.get_weather(location="Seoul")
    assert "Weather for" in text and "Temperature:" in text


def test_get_weather_needs_input(agent_mod):
    assert "Please provide" in agent_mod.get_weather()


def test_get_current_time_with_coordinates(agent_mod):
    text = agent_mod.get_current_time(latitude=35.6762, longitude=139.6503, location="Tokyo")
    assert "current local time" in text

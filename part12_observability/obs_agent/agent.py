"""Lecture Notes Part 12, slide 137: an agent for checking the adk web Trace tab · --otel_to_cloud · OTLP. 🔑 Gemini key required.

From the part12_observability folder:
  adk web --port 8000                              # view the span tree in the Trace tab
  OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318 adk web --port 8000   # also send to an OTLP backend such as Jaeger
  adk web --otel_to_cloud --port 8000              # Cloud Trace · Cloud Logging (GCP project · auth required)
"""
import os

from google.adk import Agent


def get_weather(city: str) -> dict:
    """Returns the current weather of a city. Fixed values for the lab; returns an error for unknown cities."""
    table = {"Seoul": ("Sunny", 21), "Busan": ("Cloudy", 19)}
    if city not in table:
        return {"status": "error", "message": f"No weather information for {city}"}
    sky, temp = table[city]
    return {"status": "ok", "city": city, "sky": sky, "temp_c": temp}


def get_time(city: str) -> dict:
    """Returns the current time of a city (based on Asia/Seoul, for the lab)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    return {"city": city, "time": datetime.now(ZoneInfo("Asia/Seoul")).strftime("%H:%M")}


root_agent = Agent(
    name="obs_agent",
    model=os.getenv("ADK_MODEL", "gemini-3.8-flash"),
    instruction="Check the weather with the get_weather tool and the time with the get_time tool, and answer in one or two sentences. If a tool returns an error, say so honestly.",
    tools=[get_weather, get_time],
)

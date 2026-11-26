"""Lecture Notes Part 4, slide 50: Your first agent (name · description · instruction · tools)."""
import os

from google.adk import Agent

MODEL = os.getenv("ADK_MODEL", "gemini-3.8-flash")


def get_weather(city: str) -> dict:
    """Returns the current weather for the given city.

    Args:
        city: City name (e.g. "Seoul")
    """
    data = {"Seoul": "Sunny, 18°C", "Busan": "Cloudy, 20°C"}
    if city in data:
        return {"status": "success", "report": data[city]}
    return {"status": "error", "error_message": f"No information for {city}"}


root_agent = Agent(
    name="weather_agent",
    model=MODEL,
    description="An agent that tells you the weather of a city",
    instruction="Look up the weather of the city the user asks about with get_weather and answer in one sentence. "
                "At the end, briefly add that this is an example from the {course?} class.",
    tools=[get_weather],
)

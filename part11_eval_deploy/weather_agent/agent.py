"""Agent for the part11 evaluation · deployment labs (the Part 4 slide 50 weather agent)."""
import os

from google.adk import Agent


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
    model=os.getenv("ADK_MODEL", "gemini-3.8-flash"),
    description="An agent that tells you the weather of a city",
    instruction="Look up the weather of the city the user asks about with get_weather and answer in one sentence. "
                "Pass city names in English, such as 'Seoul' or 'Busan'.",
    tools=[get_weather],
)

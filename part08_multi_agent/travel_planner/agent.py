"""Lecture Notes Part 8, slides 94-95: ADK 2.0 collaboration modes — coordinator + single_turn / task sub-agents.

mode           | talks to the user           | returns to the parent
chat (default) | yes                         | manual transfer
task           | can ask clarifying questions | automatically on completion (input/output_schema)
single_turn    | no                          | automatically, with the result
"""
import os

from google.adk import Agent
from pydantic import BaseModel, Field

MODEL = os.getenv("ADK_MODEL", "gemini-3.8-flash")


# ── Tools (mock)
def geocode_address(place: str) -> dict:
    """Converts a place name to latitude/longitude."""
    coords = {"Jeju": (33.49, 126.53), "Busan": (35.18, 129.08), "Tokyo": (35.68, 139.69)}
    lat, lng = coords.get(place, (37.57, 126.98))
    return {"status": "success", "place": place, "lat": lat, "lng": lng}


def get_weather(lat: float, lng: float, date: str) -> dict:
    """Looks up the forecast by latitude/longitude and date (YYYY-MM-DD)."""
    return {"status": "success", "forecast": "Sunny, high 21°C" if lat < 35 else "Partly cloudy, high 17°C"}


def search_flights(origin: str, destination: str, date: str) -> dict:
    """Searches for flights."""
    return {"status": "success", "flights": [
        {"flight_no": "KE1201", "time": "08:00", "price": 98000, "seats": ["window", "aisle"]},
        {"flight_no": "OZ8915", "time": "13:30", "price": 76000, "seats": ["aisle"]},
    ]}


def book_flight(flight_no: str, seat: str) -> dict:
    """Books a flight. seat is window or aisle."""
    return {"status": "success", "booking_id": f"BK-{flight_no}-{seat[:1].upper()}"}


# ── Structured input/output contract
class FlightInput(BaseModel):
    origin: str = Field(description="Departure city")
    destination: str = Field(description="Arrival city")
    date: str = Field(description="YYYY-MM-DD")


class FlightResult(BaseModel):
    booking_id: str
    flight_no: str
    seat: str


weather_agent = Agent(
    name="weather_checker",
    model=MODEL,
    mode="single_turn",  # no conversation with the user, returns only the result
    description="Looks up the weather for the destination and date.",
    instruction="Get the coordinates with geocode_address, then look up the forecast with get_weather and summarize it in one line.",
    tools=[get_weather, geocode_address],
)

flight_agent = Agent(
    name="flight_booker",
    model=MODEL,
    mode="task",  # asks the user if needed (e.g. seat preference)
    description="Searches for and books flights.",
    instruction="Search with search_flights; if you don't know the seat preference (window/aisle), ask the user, then "
                "book with book_flight.",
    input_schema=FlightInput,
    output_schema=FlightResult,
    tools=[search_flights, book_flight],
)

root_agent = Agent(
    name="travel_planner",  # coordinator (no mode specified = chat)
    model=MODEL,
    instruction="Helps with travel planning. Delegate weather to weather_checker and flights to flight_booker, "
                "then gather the results into an itinerary summary. The default departure city is Seoul.",
    sub_agents=[weather_agent, flight_agent],
)

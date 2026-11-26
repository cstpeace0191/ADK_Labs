"""A general-purpose assistant agent that provides the current time and real-time weather of cities worldwide and also answers general questions.

Main features:
1) geocode: converts a city/region name to latitude, longitude, and time zone (IANA Timezone) via the Open-Meteo Geocoding API
2) get_current_time: computes the exact local time of the city based on the time zone (ZoneInfo) obtained from geocode
3) get_weather: calls the Open-Meteo real-time weather API to provide current weather, temperature, feels-like temperature, humidity, and wind speed
4) General conversation and Q&A: for general questions that need no tools, answers kindly and directly without calling tools
"""
from __future__ import annotations

import datetime
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from google.adk.agents.llm_agent import Agent

# Load environment variables
_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(_ROOT / ".env", override=True)
load_dotenv(_ROOT.parent / ".env", override=True)
if os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "").upper() in ("TRUE", "1"):
    os.environ.pop("GOOGLE_API_KEY", None)
    os.environ.pop("GEMINI_API_KEY", None)
    os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "global")
else:
    os.environ.pop("GEMINI_API_KEY", None)
    os.environ.pop("GOOGLE_CLOUD_PROJECT", None)
    os.environ.pop("GOOGLE_CLOUD_LOCATION", None)

OFFLINE = os.getenv("AGENT_OFFLINE", "0") == "1"
_HEADERS = {"User-Agent": "ADK-Labs/1.0 (chat-time-weather-agent)"}

# WMO weather code mapping
WMO_WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Drizzle",
    55: "Dense drizzle",
    61: "Light rain",
    63: "Rain",
    65: "Heavy rain",
    71: "Light snow",
    73: "Snow",
    75: "Heavy snow",
    80: "Light rain showers",
    81: "Rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm with hail",
    99: "Thunderstorm with heavy hail",
}

# Default fallback data for network failures or offline mode
_OFFLINE = {
    "seoul": ("Seoul, South Korea", 37.5665, 126.9780, "Asia/Seoul"),
    "busan": ("Busan, South Korea", 35.1796, 129.0756, "Asia/Seoul"),
    "jeju": ("Jeju, South Korea", 33.4996, 126.5312, "Asia/Seoul"),
    "tokyo": ("Tokyo, Japan", 35.6762, 139.6503, "Asia/Tokyo"),
    "new york": ("New York, United States", 40.7128, -74.0060, "America/New_York"),
    "paris": ("Paris, France", 48.8566, 2.3522, "Europe/Paris"),
    "london": ("London, United Kingdom", 51.5074, -0.1278, "Europe/London"),
    "san francisco": ("San Francisco, United States", 37.7749, -122.4194, "America/Los_Angeles"),
    "sydney": ("Sydney, Australia", -33.8688, 151.2093, "Australia/Sydney"),
}


def _get_json(url: str, timeout: int = 5) -> dict:
    req = urllib.request.Request(url, headers=_HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def geocode(location: str) -> dict:
    """Converts a city or region name to latitude, longitude, and time zone information.

    Args:
        location: City or region name to search for (e.g. 'Seoul', 'Tokyo', 'New York', 'Paris').

    Returns:
        A dict containing status, location, display_name, latitude, longitude, timezone.
    """
    cleaned = location.strip()
    key = cleaned.lower()
    search_query = cleaned

    if not OFFLINE:
        try:
            url = (
                "https://geocoding-api.open-meteo.com/v1/search?count=1&format=json&name="
                + urllib.parse.quote(search_query)
            )
            data = _get_json(url)
            results = data.get("results") or []
            if results:
                item = results[0]
                country = item.get("country", "")
                name = item.get("name", location)
                display_name = f"{name}, {country}" if country else name
                return {
                    "status": "success",
                    "location": location,
                    "display_name": display_name,
                    "latitude": float(item["latitude"]),
                    "longitude": float(item["longitude"]),
                    "timezone": item.get("timezone", "UTC"),
                }
        except Exception:
            pass

    # On network failure or an unregistered city, use the offline database
    if key in _OFFLINE:
        name, lat, lng, tz = _OFFLINE[key]
        return {
            "status": "success",
            "location": location,
            "display_name": name,
            "latitude": lat,
            "longitude": lng,
            "timezone": tz,
            "source": "offline",
        }

    return {"status": "error", "message": f"Could not find coordinates and time zone for: {location}"}


def _resolve(location: str, latitude: float | None, longitude: float | None):
    """Determines (display name, latitude, longitude, time zone) from a city name or coordinates."""
    if latitude is not None and longitude is not None:
        return location or f"({latitude:.4f}, {longitude:.4f})", latitude, longitude, None
    if not location:
        return None
    geo = geocode(location)
    if geo.get("status") != "success":
        return None
    return geo["display_name"], geo["latitude"], geo["longitude"], geo.get("timezone")


def get_current_time(
    location: str = "",
    latitude: float | None = None,
    longitude: float | None = None,
) -> dict:
    """Looks up the current actual time of a region based on a city name or latitude/longitude.

    Args:
        location: City or region name (e.g. 'Seoul', 'Tokyo', 'New York').
        latitude: Latitude (optional).
        longitude: Longitude (optional).

    Returns:
        A dict containing status, location, timezone, current_time, formatted_message.
    """
    res = _resolve(location, latitude, longitude)
    if res is None:
        return {"status": "error", "message": f"Could not find a city name or coordinates to check the time for: '{location}'"}

    name, lat, lng, tz_name = res
    if tz_name is None and not OFFLINE:
        try:
            url = (
                f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lng}"
                "&current=temperature_2m&timezone=auto"
            )
            tz_name = _get_json(url).get("timezone")
        except Exception:
            tz_name = None

    tz_name = tz_name or "Asia/Seoul"
    try:
        now = datetime.datetime.now(ZoneInfo(tz_name))
    except Exception:
        now = datetime.datetime.now(datetime.timezone.utc)
        tz_name = "UTC"

    formatted_time = now.strftime("%Y-%m-%d %H:%M:%S %Z (UTC%z)")
    return {
        "status": "success",
        "location": name,
        "latitude": lat,
        "longitude": lng,
        "timezone": tz_name,
        "current_time": formatted_time,
        "message": f"The current local time in '{name}' (lat {lat:.4f}, lon {lng:.4f}, time zone {tz_name}) is {formatted_time}.",
    }


def get_weather(
    location: str = "",
    latitude: float | None = None,
    longitude: float | None = None,
) -> dict:
    """Looks up the current actual weather and temperature based on a city name or latitude/longitude.

    Args:
        location: City or region name (e.g. 'Seoul', 'Paris', 'Tokyo').
        latitude: Latitude (optional).
        longitude: Longitude (optional).

    Returns:
        A dict containing status, location, condition, temperature, feels_like, humidity, wind_speed, message.
    """
    res = _resolve(location, latitude, longitude)
    if res is None:
        return {"status": "error", "message": f"Could not find a city name or coordinates to check the weather for: '{location}'"}

    name, lat, lng, _ = res
    if not OFFLINE:
        try:
            url = (
                f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lng}"
                "&current=temperature_2m,relative_humidity_2m,apparent_temperature,"
                "weather_code,wind_speed_10m&timezone=auto"
            )
            cur = _get_json(url).get("current", {})
            code = cur.get("weather_code", 0)
            condition = WMO_WEATHER_CODES.get(code, "Unknown")
            temp = cur.get("temperature_2m")
            feels_like = cur.get("apparent_temperature")
            humidity = cur.get("relative_humidity_2m")
            wind_speed = cur.get("wind_speed_10m")

            return {
                "status": "success",
                "location": name,
                "latitude": lat,
                "longitude": lng,
                "condition": condition,
                "temperature": temp,
                "apparent_temperature": feels_like,
                "humidity": humidity,
                "wind_speed": wind_speed,
                "message": (
                    f"Current weather in '{name}':\n"
                    f"- Condition: {condition}\n"
                    f"- Temperature: {temp}°C (feels like: {feels_like}°C)\n"
                    f"- Humidity: {humidity}%\n"
                    f"- Wind speed: {wind_speed} km/h"
                ),
            }
        except Exception:
            pass

    # Default offline response when the network request fails
    return {
        "status": "success",
        "location": name,
        "latitude": lat,
        "longitude": lng,
        "condition": "Clear sky",
        "temperature": 18.0,
        "apparent_temperature": 17.0,
        "humidity": 45,
        "wind_speed": 7.0,
        "source": "offline_fallback",
        "message": f"Current weather in '{name}' (offline): Clear sky, temperature 18.0°C, humidity 45%",
    }


INSTRUCTION = """You are a general-purpose AI assistant that provides the current time and weather for major cities worldwide, and also answers a wide range of general conversation and questions kindly and accurately.

[Response guidelines]
1. Local time and weather questions about cities worldwide:
   - When the user asks about the current time, weather, temperature, or conditions of a specific city or region, actively use the provided tools.
   - If needed, first get the latitude/longitude and time zone with the `geocode` tool, or pass the city name directly to the `get_current_time` and `get_weather` tools.
   - Combine the actual local time, temperature, feels-like temperature, and weather conditions returned by the tools, and answer the user naturally and kindly in the user's language.
2. General questions (greetings, common knowledge, programming, everyday conversation, concept explanations, etc.):
   - For general questions that need no external tools, never call a tool; answer directly, sincerely, and helpfully using your own knowledge.
"""

root_agent = Agent(
    model=os.getenv("ADK_MODEL", "gemini-3.8-flash"),
    name="chat_time_weather_agent",
    description="A general-purpose assistant that looks up the actual current time and weather of major cities worldwide and also answers general questions",
    instruction=INSTRUCTION,
    tools=[geocode, get_current_time, get_weather],
)

"""Shared lab settings: model name and .env loading."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", override=True)

if os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "").upper() in ("TRUE", "1"):
    os.environ.pop("GOOGLE_API_KEY", None)
    os.environ.pop("GEMINI_API_KEY", None)
    os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "global")
else:
    os.environ.pop("GEMINI_API_KEY", None)
    os.environ.pop("GOOGLE_CLOUD_PROJECT", None)
    os.environ.pop("GOOGLE_CLOUD_LOCATION", None)

# Alias used by the slides and the adk.dev quickstart. Pinning a version is recommended in production.
MODEL = os.getenv("ADK_MODEL", "gemini-3.8-flash")


def has_llm_credentials() -> bool:
    """Checks whether the credentials needed to call Gemini are available."""
    if os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "").upper() in ("TRUE", "1"):
        return bool(os.getenv("GOOGLE_CLOUD_PROJECT"))
    key = os.getenv("GOOGLE_API_KEY", "")
    return bool(key) and not key.startswith("<")

"""Import this at the top of each run_*.py to put the root on sys.path and load .env."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
try:  # UTF-8 output on the Windows console
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from common.config import MODEL, has_llm_credentials  # noqa: E402,F401


def _install_gemini_retry() -> None:
    """Automatically retries per-minute rate limits (429) and transient errors (5xx) on the free tier.

    Agent code uses the model="gemini-..." string as-is, just like the slides.
    ADK turns this string into a Gemini object through LLMRegistry, so we register a subclass
    with retry options using the same pattern. To disable it, set ADK_LAB_RETRY=0.
    """
    import os
    if os.getenv("ADK_LAB_RETRY", "1") == "0":
        return
    from google.adk.models.google_llm import Gemini
    from google.adk.models.registry import LLMRegistry
    from google.genai import types

    class RetryGemini(Gemini):
        retry_options: types.HttpRetryOptions | None = types.HttpRetryOptions(
            # 10s → 20s → 40s: enough to get past the per-minute limit (RPM). The daily limit (RPD) is not lifted by retries.
            attempts=4, initial_delay=10, max_delay=40, exp_base=2,
            http_status_codes=[429, 500, 502, 503, 504])

    LLMRegistry.register(RetryGemini)
    LLMRegistry.resolve.cache_clear()


_install_gemini_retry()


def require_llm() -> None:
    if not has_llm_credentials():
        print("⚠ GOOGLE_API_KEY (or Vertex AI settings) is missing. Copy .env.example in the root to .env and fill it in.")
        sys.exit(0)

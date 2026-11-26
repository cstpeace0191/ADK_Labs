"""Lecture Notes Part 10, slide 112: RetryConfig and timeout — per-node durability (no LLM).

fetch_forecast raises ConnectionError on the first 2 attempts and succeeds on the 3rd (max_attempts=3).
If an attempt exceeds the timeout, NodeTimeoutError is raised; since it is included in exceptions, it is retried too.
(The ConnectionError tracebacks printed during the run are retry logs; this is normal behavior.)
A retry re-runs the whole node, so make write operations idempotent or move them to a node after the success.
"""
import asyncio

from google.adk import Event, Workflow
from google.adk.workflow import NodeTimeoutError, RetryConfig, node

_attempts = {"forecast": 0}


async def weather_api(city: str) -> str:
    _attempts["forecast"] += 1
    if _attempts["forecast"] < 3:
        raise ConnectionError(f"transient network error (attempt {_attempts['forecast']})")
    return f"{city}: Sunny 18°C (succeeded on attempt {_attempts['forecast']})"


@node(
    retry_config=RetryConfig(
        max_attempts=3,       # includes the original run → 2 retries
        initial_delay=0.2,    # then x2 backoff (default 1.0s, max 60s)
        jitter=0,             # 0 for tests
        exceptions=[ConnectionError, NodeTimeoutError],
    ),
    timeout=10.0,             # 10 seconds per attempt
)
async def fetch_forecast(node_input: str):
    return await weather_api(node_input.strip() or "Seoul")


def report(node_input: str):
    return Event(message=f"Forecast: {node_input}")


root_agent = Workflow(name="retry_workflow", edges=[("START", fetch_forecast, report)])

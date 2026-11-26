"""Lecture Notes Part 11, slide 128 'consume': using a remote A2A agent as a sub-agent.

First start the prime_agent A2A server (uvicorn prime_agent.agent:a2a_app --port 8001), then
    adk web          (from the a2a_demo folder → select host_agent)
or
    python ../run_a2a_client.py
"""
import os

from google.adk import Agent
from google.adk.agents.remote_a2a_agent import AGENT_CARD_WELL_KNOWN_PATH, RemoteA2aAgent

PRIME_URL = os.getenv("PRIME_AGENT_URL", "http://localhost:8001")

prime = RemoteA2aAgent(
    name="prime_agent",
    description="A remote agent that determines whether a list of integers are prime",
    agent_card=f"{PRIME_URL}{AGENT_CARD_WELL_KNOWN_PATH}",
)


def roll_dice(sides: int = 6, count: int = 3) -> dict:
    """Rolls a die."""
    import random
    return {"status": "success", "rolls": [random.randint(1, sides) for _ in range(count)]}


root_agent = Agent(
    name="host_agent",
    model=os.getenv("ADK_MODEL", "gemini-3.8-flash"),
    instruction="Roll dice yourself with roll_dice. Hand prime checking over to prime_agent.",
    tools=[roll_dice],
    sub_agents=[prime],
)

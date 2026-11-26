"""Lecture Notes Part 11, slide 128 'expose': a prime-checking agent as an A2A server.

Run (from the part11_eval_deploy/a2a_demo folder):
    uvicorn prime_agent.agent:a2a_app --port 8001
Agent card: http://localhost:8001/.well-known/agent-card.json
"""
import os

from google.adk import Agent
from google.adk.a2a.utils.agent_to_a2a import to_a2a


def check_prime(nums: list[int]) -> dict:
    """Determines whether the given integers are prime."""
    def is_prime(n: int) -> bool:
        return n > 1 and all(n % d for d in range(2, int(n ** 0.5) + 1))
    return {"status": "success", "result": {str(n): is_prime(n) for n in nums}}


root_agent = Agent(
    name="prime_agent",
    model=os.getenv("ADK_MODEL", "gemini-3.8-flash"),
    description="A remote agent that determines whether a list of integers are prime",
    instruction="When given numbers, check them with check_prime and briefly report the result.",
    tools=[check_prime],
)

a2a_app = to_a2a(root_agent, port=8001)

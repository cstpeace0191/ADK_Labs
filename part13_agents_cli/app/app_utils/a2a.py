"""Attaches A2A (JSON-RPC + Agent Card) routes to the same FastAPI app.

The agents-cli original (app_utils/a2a.py) uses a2a-sdk 1.x's create_jsonrpc_routes directly.
So that it also runs in the lab environment (google-adk 2.6 + a2a-sdk 0.3), it uses an internal helper ADK built
to absorb the a2a-sdk 0.3/1.x differences (google.adk.a2a._compat.attach_a2a_routes_to_app). It does the same thing:

  GET  {rpc_path}/.well-known/agent-card.json   ← the agent's business card (name · description · skills · call URL)
  POST {rpc_path}                               ← A2A JSON-RPC (message/send, message/stream)
"""
from __future__ import annotations

import os
from typing import TYPE_CHECKING

from google.adk.a2a import _compat  # internal API: check when the ADK version changes
from google.adk.a2a.executor.a2a_agent_executor import A2aAgentExecutor
from google.adk.a2a.utils.agent_card_builder import AgentCardBuilder

if TYPE_CHECKING:
    from fastapi import FastAPI
    from google.adk.agents import BaseAgent
    from google.adk.runners import Runner


def resolve_app_url(app_url: str | None = None) -> str:
    """The public address to put in the Agent Card. Order: explicit value → APP_URL → Agent Runtime address → local default."""
    if app_url:
        return app_url
    if env_url := os.getenv("APP_URL"):
        return env_url
    engine_id = os.getenv("GOOGLE_CLOUD_AGENT_ENGINE_ID")
    project = os.getenv("GOOGLE_CLOUD_PROJECT")
    location = os.getenv("GOOGLE_CLOUD_AGENT_ENGINE_LOCATION", "us-east1")
    if engine_id and project:
        # Agent Runtime passes the container's HTTP paths through as-is under /api
        return (f"https://{location}-aiplatform.googleapis.com/reasoningEngines/v1"
                f"/projects/{project}/locations/{location}/reasoningEngines/{engine_id}/api")
    return "http://127.0.0.1:8000"


async def attach_a2a_routes(app: FastAPI, *, agent: BaseAgent, runner: Runner,
                            task_store, rpc_path: str, app_url: str | None = None) -> None:
    """Builds the Agent Card and registers the A2A routes on app. Called once in the FastAPI lifespan."""
    card = await AgentCardBuilder(
        agent=agent,
        rpc_url=f"{resolve_app_url(app_url)}{rpc_path}/",
    ).build()
    _compat.attach_a2a_routes_to_app(
        app,
        agent_card=card,
        # the Runner is shared, so conversations arriving via A2A are also stored in the same session service
        agent_executor=A2aAgentExecutor(runner=runner),
        task_store=task_store,
        prefix=rpc_path,
    )

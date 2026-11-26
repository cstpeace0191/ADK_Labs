"""Makes every serving entrance (ADK HTTP API, A2A) use the same Session · Artifact services.

The key idea of the agents-cli generated code: register a "shared://" URI scheme in the service registry so that
get_fast_api_app(session_service_uri="shared://session") and the A2A Runner receive **the same instance**.
That way, a session created via /run_sse is also visible on the A2A side.

Priority (same as the original):
  1) SESSION_SERVICE_URI env var (e.g. sqlite:///sessions.db, postgresql://...)
  2) If GOOGLE_CLOUD_AGENT_ENGINE_ID is set, VertexAiSessionService (when deployed to Agent Runtime)
  3) Otherwise InMemorySessionService (for development)
"""
from __future__ import annotations

import functools
import os

from google.adk.artifacts import GcsArtifactService, InMemoryArtifactService
from google.adk.cli.service_registry import get_service_registry
from google.adk.cli.utils.service_factory import create_session_service_from_options

SESSION_SERVICE_URI = "shared://session"
ARTIFACT_SERVICE_URI = "shared://artifact"

_AGENT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@functools.cache
def get_session_service():
    """A single session service used across the whole process."""
    if uri := os.environ.get("SESSION_SERVICE_URI"):
        return create_session_service_from_options(base_dir=_AGENT_DIR, session_service_uri=uri)
    if engine_id := os.environ.get("GOOGLE_CLOUD_AGENT_ENGINE_ID"):
        from google.adk.sessions.vertex_ai_session_service import VertexAiSessionService

        return VertexAiSessionService(
            project=os.environ.get("GOOGLE_CLOUD_PROJECT"),
            location=os.environ.get("GOOGLE_CLOUD_AGENT_ENGINE_LOCATION")
            or os.environ.get("GOOGLE_CLOUD_LOCATION"),
            agent_engine_id=engine_id,
        )
    from google.adk.sessions import InMemorySessionService

    return InMemorySessionService()


@functools.cache
def get_artifact_service():
    """GCS if LOGS_BUCKET_NAME is set, otherwise in-memory."""
    if bucket := os.environ.get("LOGS_BUCKET_NAME"):
        return GcsArtifactService(bucket_name=bucket)
    return InMemoryArtifactService()


_registry = get_service_registry()
_registry.register_session_service("shared", lambda uri, **kw: get_session_service())
_registry.register_artifact_service("shared", lambda uri, **kw: get_artifact_service())

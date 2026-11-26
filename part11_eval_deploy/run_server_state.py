"""Lecture Notes Part 11, slides 122-123: Who is responsible for 'server and state' — checked without an LLM (🟢 no key needed).

Run: python run_server_state.py [lost|shared|factory|all]   (default all)
  lost    : without a session store, the conversation is lost when requests move from 'instance A → B' (the problem with Cloud Run defaults)
  shared  : if two instances look at the same DB (SessionService), the conversation continues (what you must do on Cloud Run)
  factory : which SessionService adk picks based on the URI and runtime environment (same code as adk web/api_server/deploy)

Instance = one server process. Here, one SessionService object imitates 'the memory of one container'.
The production DB is Cloud SQL (postgresql+asyncpg://…); here a SQLite file using the same SQLAlchemy path stands in for it.
"""
import asyncio
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import common.bootstrap  # noqa: E402,F401  (console UTF-8)

from google.adk.events import Event, EventActions  # noqa: E402
from google.adk.sessions import DatabaseSessionService, InMemorySessionService  # noqa: E402
from google.genai import types  # noqa: E402

APP, USER, SID = "weather_agent", "u1", "s1"


def line(title: str) -> None:
    print(f"\n{'=' * 8} {title} {'=' * 8}")


async def turn_on_instance_a(ss) -> None:
    """Pretend instance A handled the first request, and record the conversation event and State.

    In a real server, Runner.run_async() does this (agent code does not call append_event directly).
    """
    session = await ss.create_session(app_name=APP, user_id=USER, session_id=SID)
    await ss.append_event(session, Event(
        author="user", invocation_id="inv-1", timestamp=time.time(),
        content=types.Content(role="user", parts=[types.Part(text="My name is Minsu. Tell me the weather in Seoul")]),
        actions=EventActions(state_delta={"user_name": "Minsu", "last_city": "Seoul"})))
    print("  [instance A] handled request 1: 1 event, State {user_name: Minsu, last_city: Seoul} recorded")


async def turn_on_instance_b(ss) -> None:
    session = await ss.get_session(app_name=APP, user_id=USER, session_id=SID)
    if session is None:
        print("  [instance B] request 2 'What's my name?' → no session s1 → starts as a new conversation, doesn't know the name ✘")
        return
    print(f"  [instance B] request 2 'What's my name?' → found session s1: {len(session.events)} event(s), "
          f"State user_name={session.state.get('user_name')!r} ✔")


async def demo_lost() -> None:
    line("① No session store: each instance has its own memory (InMemorySessionService)")
    await turn_on_instance_a(InMemorySessionService())       # memory of container A
    print("  … with no requests, A scales to zero, or the next request goes to a different instance …")
    await turn_on_instance_b(InMemorySessionService())       # memory of newly started container B (empty)


async def demo_shared() -> None:
    line("② Sharing an external DB: DatabaseSessionService (production=Cloud SQL, here=SQLite)")
    with tempfile.TemporaryDirectory() as tmp:
        url = f"sqlite+aiosqlite:///{Path(tmp, 'sessions.db').as_posix()}"
        print(f"  session_service_uri = {url}")
        a = DatabaseSessionService(db_url=url)                # instance A
        await turn_on_instance_a(a)
        b = DatabaseSessionService(db_url=url)                # instance B (assume a different process)
        await turn_on_instance_b(b)
        for ss in (a, b):
            await ss.db_engine.dispose()                       # Windows: release the file lock, then delete the temp folder


def demo_factory() -> None:
    line("③ The SessionService adk picks (create_session_service_from_options)")
    import logging
    logging.getLogger("google_adk").setLevel(logging.ERROR)
    from google.adk.cli.utils.service_factory import create_session_service_from_options

    with tempfile.TemporaryDirectory() as tmp:
        cases = [
            ("local development (no URI)", None, {}),
            ("Cloud Run (no URI)", None, {"K_SERVICE": "weather-agent"}),
            ("URI = memory://", "memory://", {}),
            ("URI = sqlite (DB file)", f"sqlite:///{Path(tmp, 's.db').as_posix()}", {}),
            ("URI = agentengine://<id>", "agentengine://1234567890", {}),
        ]
        for label, uri, env in cases:
            saved = {k: os.environ.get(k) for k in env}
            os.environ.update(env)
            try:
                ss = create_session_service_from_options(base_dir=tmp, session_service_uri=uri)
                kind = type(ss).__name__
            except Exception as e:  # noqa: BLE001  (agentengine may require GCP project settings)
                kind = f"(creation failed: {type(e).__name__}) — VertexAiSessionService if you have a GCP project"
            finally:
                for k, v in saved.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v
            print(f"  {label:<26} → {kind}")
    print("  · Cloud Run is detected via the K_SERVICE env var → in-memory sessions instead of local .adk (lost on restart/scale-down)")
    print("  · That's why a Cloud Run deployment needs --session_service_uri (deploy/deploy_cloud_run.sh)")
    print("  · agentengine://<id> = a hybrid setup: the server on Cloud Run, only sessions delegated to Agent Runtime managed sessions")
    print("  · When deployed to Agent Runtime, GOOGLE_CLOUD_AGENT_ENGINE_ID is injected and managed sessions are used automatically")


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode in ("lost", "all"):
        asyncio.run(demo_lost())
    if mode in ("shared", "all"):
        asyncio.run(demo_shared())
    if mode in ("factory", "all"):
        demo_factory()


if __name__ == "__main__":
    main()

"""Lecture Notes Part 11, slide 125: Verify locally, before deploying, the container server (main.py) to be shipped with gcloud run deploy (🟢 no key needed).

Temporarily builds the same build folder as deploy_gcloud_run.sh (main.py + weather_agent/),
starts main.py's FastAPI app with TestClient, and checks that the ADK HTTP API is alive. No LLM is called.

Run (from the part11_eval_deploy folder):  python -m pytest tests/test_container_app.py -q
"""
import importlib.util
import shutil
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PART10 = Path(__file__).resolve().parents[1]
CONTAINER = PART10 / "deploy" / "container"


@pytest.fixture()
def built_app(tmp_path, monkeypatch):
    build = tmp_path / "build"
    build.mkdir()
    for name in ("main.py", "Dockerfile", "requirements.txt"):
        shutil.copy(CONTAINER / name, build / name)
    shutil.copytree(PART10 / "weather_agent", build / "weather_agent",
                    ignore=shutil.ignore_patterns("__pycache__", ".adk"))
    # In production, an external DB such as Cloud SQL. The test uses a sqlite file in a temp folder.
    monkeypatch.setenv("SESSION_SERVICE_URI", f"sqlite+aiosqlite:///{(tmp_path / 'sessions.db').as_posix()}")
    monkeypatch.setenv("GOOGLE_API_KEY", "dummy-key-not-used")
    monkeypatch.chdir(build)
    monkeypatch.syspath_prepend(str(build))
    spec = importlib.util.spec_from_file_location("container_main", build / "main.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    yield build, module.app
    for k in [k for k in sys.modules if k == "weather_agent" or k.startswith("weather_agent.")]:
        del sys.modules[k]


def test_dockerfile_runs_main_app():
    text = (CONTAINER / "Dockerfile").read_text(encoding="utf-8")
    assert "uvicorn main:app" in text and "${PORT}" in text   # starts main.py's app on the PORT that Cloud Run provides
    code = [ln for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    assert not any("GOOGLE_API_KEY" in ln for ln in code)   # don't bake the key into the image (inject with --set-secrets)


def test_server_lists_agent_and_creates_session(built_app):
    _, app = built_app
    with TestClient(app) as client:
        r = client.get("/list-apps")
        assert r.status_code == 200
        assert "weather_agent" in r.json()

        # ADK 2.6.3: the body is the initial State (dict)
        r = client.post("/apps/weather_agent/users/u1/sessions/s1", json={"city": "Seoul"})
        assert r.status_code == 200
        assert r.json()["id"] == "s1"

        r = client.get("/apps/weather_agent/users/u1/sessions/s1")
        assert r.status_code == 200
        assert r.json()["state"]["city"] == "Seoul"   # saved to the SESSION_SERVICE_URI DB

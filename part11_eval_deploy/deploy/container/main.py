"""Lecture Notes Part 11, slides 118 (Cloud Run concepts) · 122-123 (server and state) · 125 'gcloud run deploy': main.py + requirements.txt + Dockerfile.

This file is 'the server': get_fast_api_app() builds the same ADK HTTP API as adk api_server (/list-apps, sessions, /run_sse).
agents_dir = the folder containing this file → serves weather_agent/ in the same folder.

Prepare the build folder + deploy:  bash deploy/deploy_gcloud_run.sh   (from the part11_eval_deploy folder; with DRY_RUN=1 it only prints the commands)
Local check (no key needed):       python -m pytest tests/test_container_app.py -q
Local run:                         python main.py in the build folder (deploy/.build_gcloud) → http://localhost:8080/docs
"""
import os

import uvicorn
from google.adk.cli.fast_api import get_fast_api_app

AGENTS_DIR = os.path.dirname(os.path.abspath(__file__))  # serves weather_agent/ inside this folder

app = get_fast_api_app(
    agents_dir=AGENTS_DIR,
    # Production: postgresql+asyncpg://... (Cloud SQL) or agentengine://<id> / local: sqlite
    # Caution: the default sqlite file is created 'inside the container' → each Cloud Run instance has its own, and it disappears when replaced.
    #          On Cloud Run, always set SESSION_SERVICE_URI to an external DB (slides 122-123, run_server_state.py).
    session_service_uri=os.getenv("SESSION_SERVICE_URI", "sqlite+aiosqlite:///./sessions.db"),
    allow_origins=["*"],
    web=os.getenv("SERVE_WEB_UI", "false").lower() == "true",  # true only for demos
)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8080")))

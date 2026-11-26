# deploy — Cloud Deployment Scripts and Container Definitions

> Lecture notes **Part 11 · 11. Evaluation · Deployment · Operations**: deployment targets (113) · Cloud Run (114) · Agent Runtime (115) · comparison (116–117) · **servers and state (118–119)** · Cloud Run deployment (120) · **gcloud run deploy (121)** · **summary of deployment paths (122)** · Agent Runtime deployment and triggers (123)

Scripts and container examples for deploying an ADK agent (`../weather_agent`) to **Google Cloud Run** and **Agent Runtime** (formerly Agent Engine, Vertex AI).
We do not deploy during lab time (a GCP project and billing are required). Before deploying, first check "who is responsible for state" with `../run_server_state.py` (🟢 no key required).

---

## 1. Files

| File | What it does |
|---|---|
| `deploy_cloud_run.sh` | `adk deploy cloud_run` — ADK builds the server container and deploys it to Cloud Run. **You** specify the session · file · memory stores with `SESSION_URI` · `ARTIFACT_URI` · `MEMORY_URI` |
| `deploy_agent_runtime.sh` | `runtime`: `adk deploy agent_engine` — **the platform** provides server hosting · sessions · Memory Bank · `pubsub`: example Cloud Run deployment with a Pub/Sub trigger |
| `deploy_gcloud_run.sh` | **`gcloud run deploy --source .`** — creates a build folder (`.build_gcloud/` = `container/*` + `weather_agent/`) and deploys it to Cloud Run; keys via `--set-secrets`, invocation check with an ID token (`DRY_RUN=1`: print commands only) |
| `deploy_agent_runtime_sdk.py` | Agent Runtime **Python SDK** deployment: `AdkApp(agent=root_agent)` → `client.agent_engines.create(...)` (dry-run by default, actual deployment with `--deploy`) |
| `container/` | Server for gcloud deployment: `main.py` (get_fast_api_app, `SESSION_SERVICE_URI`) · `Dockerfile` (non-root user, `uvicorn main:app --port $PORT`) · `requirements.txt` · `.dockerignore` |
| `../tests/test_container_app.py` | 🟢 Local verification before deployment: temporarily creates the build folder and checks `/list-apps` · session creation · DB save |

## 2. Running (from the part11_eval_deploy folder)

The scripts deploy `./weather_agent`, so run them **from the `part11_eval_deploy` folder**.

```bash
cd part11_eval_deploy
export GOOGLE_CLOUD_PROJECT=<project-id>
export GOOGLE_CLOUD_LOCATION=asia-northeast3

# Cloud Run: you connect the state store yourself
export SESSION_URI="postgresql+asyncpg://user:pass@host:5432/adk"   # or agentengine://<id> (only sessions on Agent Runtime)
bash deploy/deploy_cloud_run.sh

# Agent Runtime: the platform attaches sessions · Memory Bank for you
bash deploy/deploy_agent_runtime.sh runtime
```

## 3. Deploying to Cloud Run with gcloud run deploy (slide 125)

With `adk deploy cloud_run`, you only provide the agent folder and ADK creates the server and Dockerfile. With `gcloud run deploy`, **you write the server code (main.py) and the Dockerfile yourself** and upload that folder.

```bash
cd part11_eval_deploy
python -m pytest tests/test_container_app.py -q          # ① Local verification (no key required)
DRY_RUN=1 bash deploy/deploy_gcloud_run.sh               # ② Check the build folder + command

# ③ Actual deployment (GCP required): store the AI Studio key in Secret Manager first
printf '%s' "$GOOGLE_API_KEY" | gcloud secrets create gemini-api-key --data-file=-
export SESSION_SERVICE_URI="postgresql+asyncpg://user:pass@host:5432/adk"
bash deploy/deploy_gcloud_run.sh                         # = gcloud run deploy weather-agent --source . ...
```

- `--source .` → Cloud Build builds the image from the Dockerfile, pushes it to Artifact Registry, and then brings up a new revision (no local Docker required).
- `--no-allow-unauthenticated` (private) → attach `TOKEN=$(gcloud auth print-identity-token)` as `Authorization: Bearer` to call `/list-apps`, `/apps/weather_agent/users/u1/sessions/s1`, and `/run_sse`.
- Do not put keys in plaintext in the image or in `--set-env-vars`. Use `--set-secrets=GOOGLE_API_KEY=gemini-api-key:latest` (with `roles/secretmanager.secretAccessor` on the service account). With Vertex AI (`USE_VERTEXAI=TRUE`), calls are made with the service account's permissions and no key.

## 4. Agent Runtime is not deployed with gcloud run deploy (slide 126)

`gcloud run deploy` creates **only Cloud Run services**. Agent Runtime (formerly Agent Engine) is deployed with one of the following.

| Method | Command | In this folder |
|---|---|---|
| ADK CLI | `adk deploy agent_engine --project … --region … --display_name … ./weather_agent` | `deploy_agent_runtime.sh runtime` |
| agents-cli | `agents-cli deploy` (default target Agent Runtime) | `../../part13_agents_cli/` |
| Python SDK | `vertexai.Client(...).agent_engines.create(agent=AdkApp(agent=root_agent), config={requirements, staging_bucket})` | `deploy_agent_runtime_sdk.py` |
| SDK (Dockerfile · image) | `client.runtimes.create(config={"image_spec": {}} or {"container_spec": {"image_uri": …}})` — google-cloud-aiplatform ≥ 1.144, must comply with the runtime contract | (not available in the lab environment's 1.132) |

## 5. Servers and State: Who Is Responsible (slides 122–123)

| Responsibility | Cloud Run (you) | Agent Runtime (the platform) |
|---|---|---|
| Server | Runs the container built by ADK (or `container/main.py`) | The platform hosts · scales (via the Vertex AI API) |
| Sessions · State | Connect directly with `--session_service_uri`. **Without it, in-memory → lost** | `GOOGLE_CLOUD_AGENT_ENGINE_ID` is injected → VertexAiSessionService automatically |
| Long-term memory | Specify directly with `--memory_service_uri` | Memory Bank built in |
| Auth · observability | IAM or public; configure Logging · Trace yourself | Vertex AI IAM, Cloud Trace · console integration |

Points to watch (as of google-adk 2.6.3):
- If you deploy to Cloud Run without a URI, ADK detects Cloud Run via the `K_SERVICE` environment variable and uses **InMemorySessionService**.
- The default value `sqlite+aiosqlite:///./sessions.db` in `container/main.py` is also **a file inside the container**, so it is created separately per instance and disappears when the instance is replaced. In production, always set `SESSION_SERVICE_URI` to an external DB.
- PostgreSQL uses an async engine, so the format is `postgresql+asyncpg://`.
- The `--trigger_oidc_*` flags (Pub/Sub trigger authentication) exist only in 2.13 and later. 2.6.3 has only `--trigger_sources`.

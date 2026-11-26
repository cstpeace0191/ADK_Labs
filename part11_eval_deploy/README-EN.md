# part11_eval_deploy — Agent Evaluation (Eval), A2A Communication, and Deployment (Deploy)

> Pairs with the lecture notes **Part 11 · 11. Evaluation · Deployment · Operations** (slides 115–129): evaluation (116) · deployment (117–127: servers and state 122–123, gcloud run deploy 125, deployment paths 126) · A2A (128).

Covers the **ADK Eval toolchain** for quantitatively measuring agent quality, the **A2A (Agent-to-Agent) protocol** for collaboration between remote agents, and **Cloud Run / Agent Runtime deployment** configuration.

---

## 1. Folder Structure

```text
part11_eval_deploy/
├── weather_agent/       # Agent under evaluation + weather.evalset.json + test_config.json
├── a2a_demo/            # Agent-to-Agent protocol demo (prime_agent server + host_agent client)
├── deploy/              # Deployment: adk deploy cloud_run · gcloud run deploy (+container/) · adk deploy agent_engine · SDK (deploy/README-EN.md)
├── tests/               # 🔑 test_weather_eval.py (AgentEvaluator) · 🟢 test_container_app.py (local verification of the server for gcloud deployment)
├── make_evalset.py      # Tool that generates an ADK-standard evalset.json file from conversation history
├── run_a2a_client.py    # Client that calls the A2A remote agent
├── run_server_state.py  # 🟢 Servers and state: session loss on instance replacement vs an external DB, and the SessionService adk picks (slides 122–123)
└── README-EN.md            # This document
```

---

## 2. Core Components

### ① Agent evaluation (Evaluation)
- **Metrics**: `tool_trajectory_avg_score` (match rate of tool call order and arguments), `response_match_score` (ROUGE-1-based final response similarity)
- **Running**: the CLI command `adk eval` or integration into a `pytest` CI pipeline (`AgentEvaluator.evaluate`)

### ② A2A (Agent-to-Agent) protocol
- Performs agent collaboration across heterogeneous/remote servers using the JSON-RPC 2.0 and Agent Card standards
- `prime_agent`: an A2A server dedicated to prime number checking (port 8001)
- `host_agent`: wraps the remote A2A URL as a `RemoteA2aAgent` tool and delegates queries to it

---

## 3. How to Run

Run from the `part11_eval_deploy` folder:

### 1) Run CLI evaluation (`adk eval`)
```bash
cd part11_eval_deploy

# Run CLI evaluation
adk eval weather_agent weather_agent/weather.evalset.json --config_file_path weather_agent/test_config.json --print_detailed_results
```

### 2) Run pytest CI quality tests
```bash
uv run pytest tests -q
```

### 3) Run the A2A remote agent collaboration demo
Two terminals are needed:
```bash
# Terminal 1: start the prime_agent A2A server (port 8001)
uv run uvicorn a2a_demo.prime_agent.agent:a2a_app --port 8001

# Terminal 2: run host_agent and send queries
uv run run_a2a_client.py
```

### 4) Check servers and state (🟢 no key required, slides 122–123)
```bash
uv run run_server_state.py            # all
uv run run_server_state.py factory    # lost | shared | factory
```
Expected output (google-adk 2.6.3):
```text
① [Instance B] Request 2 'What is my name?' → session s1 not found → starts as a new conversation, does not know the name ✘
② [Instance B] Request 2 'What is my name?' → session s1 found: 1 event, State user_name='민수' ✔
③ Local development (no URI)  → PerAgentDatabaseSessionService
   Cloud Run (no URI)         → InMemorySessionService
   URI = sqlite (DB file)     → SqliteSessionService
```
- Cloud Run is detected via the `K_SERVICE` environment variable and ends up with in-memory sessions. That is why `deploy/deploy_cloud_run.sh` is given a `SESSION_URI` (Cloud SQL `postgresql+asyncpg://…` or `agentengine://<id>`).
- When deployed to Agent Runtime, `GOOGLE_CLOUD_AGENT_ENGINE_ID` is injected and managed sessions · Memory Bank are used automatically. Details: [deploy/README-EN.md](deploy/README-EN.md)

### 5) Check gcloud run deploy preparation and Agent Runtime SDK deployment (🟢, slides 125–126)
```bash
uv run pytest tests/test_container_app.py -q             # Container server (main.py): /list-apps · session creation · DB save → 2 passed
DRY_RUN=1 bash deploy/deploy_gcloud_run.sh              # Prints only the build folder (.build_gcloud) + gcloud run deploy command
uv run deploy/deploy_agent_runtime_sdk.py               # Prints AdkApp creation + client.agent_engines.create config (dry-run)
```
- `gcloud run deploy` is **Cloud Run only**. Agent Runtime is deployed with `adk deploy agent_engine` · `agents-cli deploy` · the Python SDK. Details: [deploy/README-EN.md](deploy/README-EN.md)

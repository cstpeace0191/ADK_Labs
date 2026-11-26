# a2a_demo — Agent-to-Agent (A2A) Remote Communication Demo

A lab in which two independent agents (`host_agent` and `prime_agent`) collaborate remotely through the standard A2A protocol (Agent Card + JSON-RPC).

---

## 1. Architecture and Roles

```
[User] ──▶ host_agent (client)
                 │
                 ▼ (A2A JSON-RPC call: http://localhost:8001/a2a)
             prime_agent (server dedicated to prime number checking)
```

1. **`prime_agent` (A2A server)**:
   - Exposes a FastAPI-based A2A endpoint (`a2a_app`)
   - Carries a prime-checking tool (`is_prime`) and publishes an Agent Card
2. **`host_agent` (A2A client)**:
   - Uses the `RemoteA2aAgent` class to attach the remote `http://localhost:8001` to the agent like a tool

---

## 2. How to Run

Work from the `part11_eval_deploy` folder:

```bash
cd part11_eval_deploy

# Terminal 1: start the prime_agent server (port 8001)
uv run uvicorn a2a_demo.prime_agent.agent:a2a_app --port 8001

# Terminal 2: run host_agent queries
uv run run_a2a_client.py
```

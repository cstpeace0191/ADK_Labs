# retry_workflow — Automatic Retry Workflow for Transient Errors

A pattern that increases system resilience by automatically retrying according to a configured policy when there is a transient network disconnection (`ConnectionError`) or an external API delay.

---

## 1. How It Works

- **Entry point**: `root_agent` in `agent.py`
- **Simulation scenario**:
  - `weather_api`: deliberately raises `ConnectionError("일시적 네트워크 오류")` ("transient network error") on the 1st and 2nd calls
  - The workflow node runner detects the exception and calls again a 3rd time after the configured retry interval (backoff)
  - On the 3rd attempt it receives a normal response (`부산: 맑음 18°C` — "Busan: sunny 18°C") and the task completes successfully

---

## 2. How to Run

🟢 **Runs without an LLM key.**

```bash
cd part10_dynamic_hitl
uv run run_part10.py
```

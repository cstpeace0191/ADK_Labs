# openapi_agent — REST API Integration Agent Based on an OpenAPI Spec

A lab that reads an internal REST API specification (`hr_api.yaml`) and automatically converts each endpoint into an agent tool without writing any separate function code.

---

## 1. How It Works

- **Entry point**: `root_agent` (`hr_bot`) in `agent.py`
- **OpenAPI spec (`hr_api.yaml`)**:
  - `operationId: get_leave_balance` → automatically registered as the agent tool `get_leave_balance`
  - `operationId: list_holidays` → automatically registered as the agent tool `list_holidays`
- **Dynamic auth header injection**:
  ```python
  hr_tools = OpenAPIToolset(
      spec_str=spec,
      spec_str_type="yaml",
      header_provider=lambda ctx: {"X-API-Key": os.getenv("HR_API_KEY", "demo-hr-key")},
  )
  ```
  Instead of hardcoding the API key, it is safely injected into the request headers via an environment variable and a dynamic lambda function.

---

## 2. How to Run

Work from the `part06_tools` folder; two terminals are needed:

```bash
cd part06_tools

# Terminal 1: start the HR mock server (localhost:8000)
uv run openapi_agent/hr_mock_server.py

# Terminal 2: test tool calls
uv run run_tools.py openapi
```

### Example query
```text
User: How many vacation days does Cheol-su have left?
Agent: [calls HR API get_leave_balance]
Agent: Cheol-su has 12 days of annual leave remaining.
```

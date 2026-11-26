# part06_tools — ADK Tools (Extending and Integrating Tools)

> Pairs with the lecture notes **Part 6 · 06. Tools: The Agent's Hands and Feet** (slides 75–82). Skills (SkillToolset) are in Part 5 → [`../part05_skills/`](../part05_skills/README-EN.md)

Covers five tool patterns through which an agent in Google ADK interacts with the outside world (**Function Tool + Context/Confirmation**, **AgentTool**, **MCP**, **OpenAPI**, **Long Running Tool**).

---

## 1. Folder Structure and Sub-Agents

```text
part06_tools/
├── shop_agent/          # ToolContext (manipulating cart State) + user confirmation before checkout (require_confirmation)
├── analyst_agent/       # AgentTool: registers other agents (code executor, web searcher) as tools
├── mcp_agent/           # McpToolset: Model Context Protocol filesystem server integration (requires Node.js)
├── openapi_agent/       # OpenApiToolset: automatic tool generation for REST APIs from hr_api.yaml (+ mock server)
├── refund_agent/        # LongRunningFunctionTool: asynchronous approval/sign-off waiting tool pattern
├── data/reports/        # Sample text/markdown files for the mcp_agent lab
├── run_tools.py         # 🔑 part06 unified lab runner (shop · analyst · mcp · openapi · refund)
└── README-EN.md            # This document
```

---

## 2. Key Concepts and Features per Tool

| Subfolder | Core tool class | Main mechanism |
|---|---|---|
| **shop_agent** | `FunctionTool` | Changes session `state['cart']` via `ToolContext`; emits an event before checkout with `require_confirmation=True` |
| **analyst_agent** | `AgentTool` | Calls sub-agents (`searcher`, `calculator`) like functions to delegate calculation and search |
| **mcp_agent** | `McpToolset` | Stdio communication with Anthropic's standard MCP server (`@modelcontextprotocol/server-filesystem`) |
| **openapi_agent** | `OpenApiToolset` | Reads an OpenAPI 3.0 spec (`hr_api.yaml`) and automatically converts REST API endpoints into function tools |
| **refund_agent** | `LongRunningFunctionTool` | Returns an `invocation_id` instead of producing a result immediately, then has the approval result injected later |

---

## 3. What Each Project Tests

For each project: **what it verifies**, and **which scenario** `run_tools.py` uses to check it.

### 🛒 shop_agent — Function Tool · ToolContext · user confirmation before execution (slides 77, 82)
- **What it tests**
  1. **Plain Python functions as tools**: the tool schema is generated automatically from type hints and the docstring alone (`list_products`, `add_to_cart`, `view_cart`)
  2. **Session State via ToolContext**: values written to `tool_context.state["cart"]` are recorded as a `state_delta` event, and the cart persists into the next turn
  3. **Errors returned as values, not exceptions**: a quantity below 1 or an unknown product ID returns `{"status": "error", "error_message": ...}`
  4. **Human confirmation for hard-to-undo actions**: with `FunctionTool(checkout, require_confirmation=True)`, an `adk_request_confirmation` call is raised just before checkout, and payment only runs after approval (`{"confirmed": True}`)
- **Runner scenario** (`uv run run_tools.py shop`)
  1. "Add 1 keyboard and 2 mice to my cart" → looks up IDs with `list_products`, calls `add_to_cart` twice, prints `state_delta`
  2. "Show me my cart" → `view_cart` computes the total (89,000 + 25,000×2 = 139,000 KRW)
  3. "Check out" → `adk_request_confirmation` (pending) → the runner injects approval → `checkout` runs and returns order `ORD-0001`

### 📊 analyst_agent — AgentTool (slide 79)
- **What it tests**
  1. **Working around Gemini built-in tool limits**: `google_search` and `BuiltInCodeExecutor` are hard to mix with other tools in one agent, so each gets a dedicated agent (`searcher`, `calculator`) wrapped in `AgentTool`, which the parent calls like a function
  2. **Mixing tool kinds**: two AgentTools and plain function tools (`list_products`, `add_to_cart`, imported from `shop_agent`) registered on the same agent
- **Runner scenario** (`uv run run_tools.py analyst`)
  1. "Search for the latest Python version of Google ADK" → calls `searcher` (web search + summary with sources)
  2. "Calculate the sum of the primes from 1 to 100" → calls `calculator` (writes and runs code to get the exact value, 1060)

### 📁 mcp_agent — McpToolset (slide 80)
- **What it tests**
  1. **Connecting external tools over a standard protocol**: launches the `npx @modelcontextprotocol/server-filesystem` server over Stdio and registers the tools it exposes as ADK tools
  2. **Least privilege**: `tool_filter=["read_text_file", "read_file", "list_directory"]` exposes only read tools; write/delete tools are blocked
  3. **Scoped access**: the server is only given the `data/reports/` folder
  4. **Cleanup**: `fs_tools.close()` shuts down the MCP server process after the run
- **Runner scenario** (`uv run run_tools.py mcp`)
  - "What files are in the reports folder, and what is the Q3 sales issue?" → `list_directory` → `read_text_file(q3_sales.md)` → summary

### 🏢 openapi_agent — OpenAPIToolset + auth header (slide 81)
- **What it tests**
  1. **Spec → tools, automatically**: each `operationId` in `hr_api.yaml` (`get_leave_balance`, `list_holidays`) becomes a tool name
  2. **Keeping credentials out of code**: the API key is read from the `HR_API_KEY` environment variable (Secret Manager in production) and attached as an `X-API-Key` header via `header_provider`
  3. **Real HTTP calls**: the mock server (`hr_mock_server.py`, FastAPI, port 8077) validates the key (401 on mismatch, 404 for an unknown employee ID)
- **Runner scenario** (`uv run run_tools.py openapi`, start the mock server first)
  1. "How many days of annual leave does employee E1001 have left?" → `get_leave_balance` → 11.5 days
  2. "What company holidays are left this year?" → `list_holidays` → Dec 25 Christmas, Dec 31 Company Founding Day

### 💸 refund_agent — LongRunningFunctionTool (slide 82)
- **What it tests**
  1. **Waiting on asynchronous approval**: the tool immediately returns `{"status": "pending", "ticket": ...}` and its call ID is recorded in the event's `long_running_tool_ids`
  2. **Injecting the result later**: when the external system (a manager) sends its decision as a `FunctionResponse` with **the same function_call id**, the agent resumes and reports the outcome to the user
- **Runner scenario** (`uv run run_tools.py refund`)
  1. "Refund 35000 KRW for order ORD-1001" → `request_refund` (pending), issues `TICKET-0001` → tells the user it is awaiting approval
  2. The runner injects the manager's approval `{"status": "approved", "approver": "manager_kim"}` → the agent reports that the refund was approved

### Summary: shop's confirmation vs refund's long-running tool

| | shop_agent (`require_confirmation`) | refund_agent (`LongRunningFunctionTool`) |
|---|---|---|
| When the tool runs | **After** the user approves | **Immediately** (returns pending) |
| What it waits for | User confirmation (`adk_request_confirmation`) | The external system's / manager's decision |
| How it resumes | Reply with `{"confirmed": True}` | Reply with the final result on the original function_call id |

---

## 4. How to Run

Run all commands from the `part06_tools` folder.

### ① Unified runner (🔑 Gemini key required)
```bash
cd part06_tools

# Run all tools sequentially
uv run run_tools.py all

# Run only a selected tool
uv run run_tools.py shop
uv run run_tools.py analyst
uv run run_tools.py refund
```

### ② Running tools that need an external server

#### 1) OpenAPI tool (`openapi_agent`)
Start the mock HR server first, then run:
```bash
# Terminal 1: start the mock server (port 8077)
uv run openapi_agent/hr_mock_server.py

# Terminal 2: run the agent
uv run run_tools.py openapi
```

#### 2) MCP filesystem tool (`mcp_agent`)
Node.js (`npx`) must be installed:
```bash
uv run run_tools.py mcp
```
> ⚠ **MCP version note**: ADK 2.6 is compatible with `mcp 1.x`. If you run into problems, run `uv pip install "mcp>=1.24,<2"`.

### ③ Interactive interfaces (`adk web` / `adk run`)
```bash
# Chat with the shopping agent
adk run shop_agent

# Run the web dev UI (http://localhost:8000)
adk web --port 8000
```

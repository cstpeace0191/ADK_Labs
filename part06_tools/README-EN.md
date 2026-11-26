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

## 3. How to Run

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
# Terminal 1: start the mock server (port 8000)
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

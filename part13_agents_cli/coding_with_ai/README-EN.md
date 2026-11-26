# Coding with AI: Giving Coding Agents ADK Expertise

A setup lab that pairs with the two "Coding with AI" slides (146–147) in Part 13 of the lecture notes.
Source: [adk.dev/tutorials/coding-with-ai](https://adk.dev/tutorials/coding-with-ai/)

There are three ways to give ADK knowledge to AI coding tools (Antigravity · Claude Code · Cursor, etc.).

| Method | What it provides | Setup |
|---|---|---|
| Agents CLI skills | "How to build it": procedures for the development lifecycle · scaffolding · evaluation · deployment · observability | `uvx google-agents-cli setup` |
| ADK Docs MCP server | "What the latest API is": documentation search · read tools | `mcp.json` below |
| ADK Docs Index | Machine-readable documentation files | [llms.txt](https://adk.dev/llms.txt) · [llms-full.txt](https://adk.dev/llms-full.txt) |

## 1. Install the Agents CLI Skills

```bash
uvx google-agents-cli setup
```

The following skills are installed.
- Development lifecycle and coding guide
- Project scaffolding
- Evaluation methodology and scoring
- Deployment to Agent Runtime · Cloud Run · GKE
- Publishing to Gemini Enterprise
- Traces · logging · integrations
- Python API quick reference and documentation index

## 2. Connect the ADK Docs MCP Server

`uv` (uvx) is required. The server is [mcpdoc](https://pypi.org/project/mcpdoc/); it reads `adk.dev/llms.txt` and provides the following two tools.
- `list_doc_sources`: list of registered documentation sources
- `fetch_docs`: read a specified documentation page

### Claude Code

```bash
claude mcp add adk-docs --transport stdio -- uvx --from mcpdoc --with "mcp<2" mcpdoc --urls AgentDevelopmentKit:https://adk.dev/llms.txt --transport stdio
```

### Antigravity · Cursor · other MCP-capable tools

Put the contents of [`mcp.json`](mcp.json) into each tool's MCP config file.
- Antigravity: agent panel `...` → MCP store → Manage MCP Servers → View raw config → `mcp_config.json`
- Cursor: Settings → Tools & MCP → New MCP Server → `mcp.json`

The `mcp<2` constraint is there because mcpdoc uses the FastMCP API of MCP 1.x. It is the same reason the part06 MCP lab requires `mcp` 1.x.

## 3. Verify the Server (optional)

Perform the MCP calls a coding agent makes (initialize → tools/list → tools/call) yourself.

```bash
uv run --no-project --with "mcp<2" check_mcpdoc.py
```

If it works, the following is printed.
- Tool list: `list_doc_sources`, `fetch_docs`
- Part of the `llms.txt` index
- Body length of the `graphs/retry` page

> This script downloads and runs mcpdoc from PyPI. It was not run for verification on the lecture PC because of permissions for executing external code. Check the results when you first run it on a student PC.

## 4. Try It

Ask a coding agent connected to the MCP server something like the following.
- "Look up the ADK docs and attach a RetryConfig to the fetch node of this Workflow"
- "Based on the adk.dev docs, tell me the command to deploy this agent to Cloud Run"

The agent reads `llms.txt` through the docs MCP, picks the relevant pages, and then writes code grounded in their content.

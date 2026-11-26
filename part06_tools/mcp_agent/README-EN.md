# mcp_agent — Model Context Protocol (MCP) Filesystem Agent

An agent that integrates with an **MCP (Model Context Protocol)** server — proposed by Anthropic and now established as an industry standard — to browse and read the local filesystem over a standard protocol.

---

## 1. How It Works

- **Entry point**: `root_agent` (`file_assistant`) in `agent.py`
- **Connected MCP server**:
  - `npx -y @modelcontextprotocol/server-filesystem [data/reports]`
  - Launches the Node.js-based MCP server process as a child process over a Stdio (standard input/output) channel
- **Principle of least privilege (`tool_filter`)**:
  ```python
  fs_tools = McpToolset(
      ...,
      tool_filter=["read_text_file", "read_file", "list_directory"],
  )
  ```
  File write/delete tools are excluded, and only read-related tools are exposed to the agent for safety.

---

## 2. Prerequisites and How to Run

1. **Prerequisites**:
   - Node.js (the `npx` command must be available)
   - `mcp` version 1.x (`uv pip install "mcp>=1.24,<2"`)
2. **Run command (`part06_tools` folder)**:
   ```bash
   cd part06_tools
   uv run run_tools.py mcp
   ```

### Target file location
The agent answers by reading the `q3_sales.md` and `team_notice.txt` files in the `part06_tools/data/reports/` folder.

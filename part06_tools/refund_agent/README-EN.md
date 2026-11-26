# refund_agent — Long-Running (LongRunningFunctionTool) Refund Agent

An agent using the `LongRunningFunctionTool` pattern to handle tasks that require asynchronous approval from an external system or sign-off by an administrator.

---

## 1. How It Works

- **Entry point**: `root_agent` (`refund_agent`) in `agent.py`
- **Workflow**:
  1. The user requests a refund: `Refund 50000 won for ORD-1001`
  2. The model calls the `request_refund` tool:
     - The tool does not finalize the result immediately; it returns `status: pending`, `ticket: TICKET-0001`
  3. The Runner registers that tool call ID (`function_call.id`) in `long_running_tool_ids` and waits
  4. After an external administrator approves, a `FunctionResponse` with the same `function_call.id` is injected into the session, and the agent outputs the final refund-completed message

---

## 2. How to Run

Run from the `part06_tools` folder:

```bash
cd part06_tools
uv run run_tools.py refund
```

### Expected output example
```text
[user] Refund 50000 won for ORD-1001
   tool call (pending): request_refund {'amount': 50000, 'order_id': 'ORD-1001'}
   final: Your refund request for ORD-1001 (ticket: TICKET-0001) has been received and is awaiting administrator approval.
[approval injected] TICKET-0001
   tool resp: request_refund -> {'status': 'approved', 'processed_at': '...'}
   final: Dear customer, the refund of 50,000 won for ORD-1001 has been approved.
```

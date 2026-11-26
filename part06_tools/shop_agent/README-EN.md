# shop_agent — Shopping Cart and Checkout Approval Agent

An agent demonstrating session State changes using `ToolContext` and a pre-confirmation mechanism (`require_confirmation`) for hard-to-reverse operations.

---

## 1. How It Works

- **Entry point**: `root_agent` in `agent.py`
- **Key features**:
  1. **`ToolContext` parameter**:
     - The `tool_context: ToolContext` argument of the `add_to_cart`, `view_cart`, and `checkout` functions is automatically excluded from the model's function schema.
     - Inside the function you can manipulate `tool_context.state['cart']` directly, and these changes are recorded in the event's `state_delta`.
  2. **`require_confirmation=True`**:
     ```python
     FunctionTool(func=checkout, require_confirmation=True)
     ```
     - Before running the checkout function, it emits an `adk_request_confirmation` event and waits for the user's approval response.

---

## 2. How to Run

Run from the `part06_tools` folder:

```bash
cd part06_tools

# Run the script (automatically demonstrates adding to the cart and then sending an approval response)
uv run run_tools.py shop

# Interactive terminal run
adk run shop_agent
```

### Example conversation flow
```text
User: Put one mouse and one keyboard in my cart
Agent: [calls add_to_cart -> state_delta: {'cart': [...]}]
Agent: I added 1 wireless mouse and 1 mechanical keyboard to your cart.
User: Check out
Agent: [tool call (pending): adk_request_confirmation {'action': 'checkout'}]
Human: [sends approval]
Agent: Payment completed successfully. (Total: 114,000 won)
```

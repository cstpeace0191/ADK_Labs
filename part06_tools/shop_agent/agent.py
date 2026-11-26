"""Lecture Notes Part 6, slide 77: Function Tool — the signature and docstring are the API.

- Type hints are required; put argument formats and examples in the docstring
- Return status · error_message instead of raising exceptions
- ToolContext is automatically excluded from the schema, and state writes are recorded as state_delta
- Side effects (payment) get human confirmation via require_confirmation (slide 82 'tool confirmation')
"""
import os

from google.adk import Agent
from google.adk.tools import FunctionTool, ToolContext

CATALOG = {"SKU-123": ("Wireless Mouse", 25000), "SKU-456": ("Mechanical Keyboard", 89000),
           "SKU-789": ("USB-C Hub", 39000)}


def list_products() -> dict:
    """Returns the list of products on sale."""
    return {"status": "success",
            "products": [{"id": k, "name": n, "price": p} for k, (n, p) in CATALOG.items()]}


def add_to_cart(item_id: str, qty: int, tool_context: ToolContext) -> dict:
    """Adds a product to the cart.

    Args:
        item_id: Product ID (e.g. "SKU-123")
        qty: Quantity, 1 or more
    Returns:
        status and the current number of items in the cart
    """
    if qty < 1:
        return {"status": "error", "error_message": "qty>=1"}
    if item_id not in CATALOG:
        return {"status": "error", "error_message": f"No such product: {item_id}"}
    cart = tool_context.state.get("cart", [])
    cart.append({"id": item_id, "qty": qty})
    tool_context.state["cart"] = cart  # recorded as state_delta
    return {"status": "success", "count": len(cart)}


def view_cart(tool_context: ToolContext) -> dict:
    """Returns the current cart and the total amount."""
    cart = tool_context.state.get("cart", [])
    total = sum(CATALOG[c["id"]][1] * c["qty"] for c in cart)
    return {"status": "success", "cart": cart, "total": total}


def checkout(tool_context: ToolContext) -> dict:
    """Checks out the cart. (a hard-to-undo action → human confirmation before running)"""
    cart = tool_context.state.get("cart", [])
    if not cart:
        return {"status": "error", "error_message": "The cart is empty"}
    total = sum(CATALOG[c["id"]][1] * c["qty"] for c in cart)
    tool_context.state["cart"] = []
    return {"status": "success", "paid": total, "order_id": "ORD-0001"}


root_agent = Agent(
    name="shop_agent",
    model=os.getenv("ADK_MODEL", "gemini-3.8-flash"),
    description="A shopping assistant that looks up products and manages the cart",
    instruction="Use the list_products tool for products, add_to_cart to add, view_cart to check, and checkout to pay. "
                "If the user asks by product name, find the ID with list_products and proceed. "
                "When asked to check out, call checkout right away without asking back (ADK collects the user's confirmation).",
    tools=[list_products, add_to_cart, view_cart,
           FunctionTool(checkout, require_confirmation=True)],
)

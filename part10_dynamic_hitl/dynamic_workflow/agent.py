"""Lecture Notes Part 10, slide 107: Dynamic Workflow — Python control flow instead of edges (no LLM).

Child nodes are scheduled from code with ctx.run_node(child, node_input=...).
A parent node that calls run_node must have rerun_on_resume=True.
Output: sum of squares=14
"""
from google.adk import Context, Event, Workflow
from google.adk.workflow import node


@node(name="square")
def square(node_input: int):
    return node_input * node_input


@node(rerun_on_resume=True)  # required for a parent that calls run_node
async def orchestrate(ctx: Context, node_input: str):
    total = 0
    for i in range(1, 4):  # an ordinary for loop
        total += await ctx.run_node(square, node_input=i)
    yield Event(message=f"sum of squares={total}")


root_agent = Workflow(name="dynamic", edges=[("START", orchestrate)])

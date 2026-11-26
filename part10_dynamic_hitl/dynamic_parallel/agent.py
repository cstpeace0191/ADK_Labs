"""Lecture Notes Part 10, slide 108: Dynamic parallel execution (asyncio.gather) and parallel_worker (no LLM).

- research      : takes a list of topics and runs search_topic in parallel, capped at 5
- followups     : at most 3 follow-up investigations per finding, up to depth 2 only (model suggests + code caps)
- review_case   : @node(parallel_worker=True) → same work on each list item, results in input order
Example input: "ADK, LangGraph, AutoGen"
"""
import asyncio

from google.adk import Context, Event, Workflow
from google.adk.workflow import node

MAX_TOPICS, MAX_FOLLOWUPS, MAX_DEPTH = 5, 3, 2


@node(name="search_topic")
async def search_topic(node_input: dict):
    await asyncio.sleep(0.05)  # simulates an external search API call
    topic, depth = node_input["topic"], node_input["depth"]
    # a hypothetical 'model suggestion': subtopics to investigate further
    suggestions = [f"{topic}/sub{i}" for i in range(1, 6)] if depth < MAX_DEPTH else []
    return {"topic": topic, "depth": depth, "finding": f"{topic} summary", "suggest": suggestions}


@node(rerun_on_resume=True)
async def research(ctx: Context, node_input: str):
    topics = [t.strip() for t in node_input.split(",") if t.strip()][:MAX_TOPICS]  # capped at 5
    frontier = [{"topic": t, "depth": 1} for t in topics]
    findings = []
    while frontier:
        results = await asyncio.gather(*[ctx.run_node(search_topic, node_input=x) for x in frontier])
        findings.extend(results)
        # even if the model says 'let's dig deeper', the code sets the count and depth caps
        frontier = [{"topic": s, "depth": r["depth"] + 1}
                    for r in results for s in r["suggest"][:MAX_FOLLOWUPS]
                    if r["depth"] + 1 <= MAX_DEPTH]
    yield Event(message=f"Research done: {len(findings)} findings ({len(topics)} topics, follow-ups ≤{MAX_FOLLOWUPS}, depth ≤{MAX_DEPTH})")
    yield Event(output=[{"topic": f["topic"], "depth": f["depth"]} for f in findings])


@node(parallel_worker=True, max_parallel_workers=4)
def review_case(node_input: dict):
    return {"topic": node_input["topic"], "score": 10 - node_input["depth"] * 3}


def summarize(node_input: list):
    top = sorted(node_input, key=lambda x: -x["score"])[:3]
    return Event(message=f"Top 3 by score: {top}")


root_agent = Workflow(name="dynamic_parallel", edges=[
    ("START", research, review_case, summarize),
])

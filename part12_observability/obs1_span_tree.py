"""obs1 — The span tree and GenAI attributes that ADK creates (Lecture Notes Part 12, slides 133–135). 🟢 Runs without an LLM.

Run: python obs1_span_tree.py [tree|attrs|legacy|all]
  tree   : span tree and bar chart of one turn (model → tool → model)
  attrs  : gen_ai.* attributes of each span (OpenTelemetry GenAI semantic conventions)
  legacy : compares span names with ADK_TELEMETRY_SCHEMA_VERSION_OPT_IN=1 (legacy format)
"""
import asyncio
import os
import subprocess
import sys

import _path  # noqa: F401
from _obs import install_telemetry, print_span_tree, run_turn, section, trace_ids, weather_agent

SPAN_EXPORTER, _ = install_telemetry()   # ← register the provider before running ADK


async def one_turn():
    SPAN_EXPORTER.clear()
    await run_turn(weather_agent(), "Tell me the weather in Seoul")
    return SPAN_EXPORTER.get_finished_spans()


def tree():
    section("tree: span tree of one turn (google-adk default format = schema v2)")
    spans = asyncio.run(one_turn())
    print_span_tree(spans)
    print(f"\n  {len(spans)} spans · {len(trace_ids(spans))} trace_id(s) → one request = one trace")
    print("  span name = '{gen_ai.operation.name} {target}' — invoke_workflow > invoke_agent > generate_content / execute_tool")


def attrs():
    section("attrs: span attributes (gen_ai.* = GenAI semantic conventions, gcp.vertex.agent.* = for linking ADK events)")
    spans = asyncio.run(one_turn())
    print_span_tree(spans, attrs=["gen_ai.", "gcp.vertex.agent."], width=60)
    llm = [s for s in spans if s.name.startswith("generate_content")]
    inp = sum(s.attributes.get("gen_ai.usage.input_tokens", 0) for s in llm)
    out = sum(s.attributes.get("gen_ai.usage.output_tokens", 0) for s in llm)
    print(f"\n  {len(llm)} model calls · total input tokens {inp} · total output tokens {out}  ← the starting point for cost calculation")
    has_content = any(k in s.attributes for s in spans for k in ("gen_ai.input.messages", "gen_ai.tool.call.arguments"))
    print(f"  Are there 'content' attributes such as prompts and tool args? {has_content}  (not recorded by default → obs2)")


def legacy():
    section("legacy: comparing span names of schema v1 (legacy) and v2 (default)")
    if os.getenv("_OBS_CHILD"):
        spans = asyncio.run(one_turn())
        print_span_tree(spans)
        return
    for ver in ("2", "1"):
        print(f"\n  ADK_TELEMETRY_SCHEMA_VERSION_OPT_IN={ver}")
        env = {**os.environ, "ADK_TELEMETRY_SCHEMA_VERSION_OPT_IN": ver, "_OBS_CHILD": "1", "PYTHONIOENCODING": "utf-8"}
        out = subprocess.run([sys.executable, __file__, "legacy"], env=env, capture_output=True, text=True,
                             encoding="utf-8").stdout
        print("\n".join(line for line in out.splitlines() if "|" in line))
    print("\n  v1: invocation > invoke_agent > call_llm > generate_content (same shape as earlier versions such as 2.6.3)")
    print("  v2: invoke_workflow > invoke_agent > generate_content — call_llm was dropped to follow the OTel GenAI conventions")


ITEMS = {"tree": tree, "attrs": attrs, "legacy": legacy}

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for k, fn in ITEMS.items():
        if which in (k, "all"):
            fn()

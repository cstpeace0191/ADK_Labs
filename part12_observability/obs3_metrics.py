"""obs3 — ADK built-in metrics and custom metrics (Lecture Notes Part 12, slide 136). 🟢 Runs without an LLM.

Run: python obs3_metrics.py [builtin|custom|all]
  builtin : metrics recorded by ADK after three requests (name · type · unit · dimensions) and a summary of values
  custom  : records your own metric (tool error count) directly in a Plugin's after_tool_callback
"""
import asyncio
import sys

import _path  # noqa: F401
from _obs import install_telemetry, iter_metrics, run_turn, section, weather_agent
from opentelemetry import metrics
from opentelemetry.sdk.metrics.export import Histogram, Sum

_, READER = install_telemetry()

QUESTIONS = [
    ("Tell me the weather in Seoul", [("get_weather", {"city": "Seoul"}), "Seoul is sunny and 21°C."]),
    ("What about Busan?", [("get_weather", {"city": "Busan"}), "Busan is cloudy and 19°C."]),
    ("What about Jeju?", [("get_weather", {"city": "Jeju"}), ("get_weather", {"city": "Jeju-si"}), "The weather in Jeju could not be confirmed."]),
]


def make_plugin():
    """A Plugin that increments the lab.tool.errors counter by 1 when a tool result has status=error."""
    from google.adk.plugins.base_plugin import BasePlugin

    meter = metrics.get_meter("obs_lab")
    tool_errors = meter.create_counter("lab.tool.errors", unit="1", description="Number of tool calls that returned an error")

    class ToolErrorMetricsPlugin(BasePlugin):
        async def after_tool_callback(self, *, tool, tool_args, tool_context, result):
            if isinstance(result, dict) and result.get("status") == "error":
                tool_errors.add(1, {"gen_ai.tool.name": tool.name, "gen_ai.agent.name": tool_context.agent_name})
            return None   # do not change the result

    return ToolErrorMetricsPlugin(name="tool_error_metrics")


async def run_all(plugins=None):
    for q, script in QUESTIONS:
        await run_turn(weather_agent(script), q, plugins=plugins, show=False)


def _summary(m) -> list[str]:
    out = []
    for p in m.data.data_points:
        attrs = {k.replace("gen_ai.", ""): v for k, v in p.attributes.items()
                 if k in ("gen_ai.agent.name", "gen_ai.tool.name", "gen_ai.token.type", "gen_ai.request.model")}
        if isinstance(m.data, Histogram):
            out.append(f"      {attrs}  count={p.count} sum={round(p.sum, 4)}")
        elif isinstance(m.data, Sum):
            out.append(f"      {attrs}  value={p.value}")
    return out


DONE = False


def ensure_run():
    global DONE
    if not DONE:
        asyncio.run(run_all(plugins=[make_plugin()]))
        DONE = True


def builtin():
    section("builtin: metrics recorded by ADK after 3 requests (meter: gcp.vertex.agent)")
    ensure_run()
    for scope, m in iter_metrics(READER.get_metrics_data()):
        if scope != "gcp.vertex.agent":
            continue
        kind = "Counter" if isinstance(m.data, Sum) else type(m.data).__name__
        print(f"  {m.name:<52} {kind:<9} {m.unit}")
        if m.name in ("gen_ai.invoke_agent.duration", "gen_ai.client.token.usage", "gen_ai.execute_tool.duration",
                      "gen_ai.invoke_agent.tool_calls"):
            print("\n".join(_summary(m)))
    print("\n  The same metric split by attributes (dimensions): per agent · per model · per tool · per token type")


def custom():
    section("custom: your own metric lab.tool.errors recorded by a Plugin")
    ensure_run()
    found = False
    for scope, m in iter_metrics(READER.get_metrics_data()):
        if m.name == "lab.tool.errors":
            found = True
            print(f"  {m.name} (meter: {scope})")
            print("\n".join(_summary(m)))
    if not found:
        print("  (nothing recorded)")
    print("\n  The tool failed twice on the Jeju question → value=2. Alerting when this value rises is where operational metrics start")


ITEMS = {"builtin": builtin, "custom": custom}

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for k, fn in ITEMS.items():
        if which in (k, "all"):
            fn()

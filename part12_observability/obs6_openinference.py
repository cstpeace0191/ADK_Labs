"""obs6 — OpenInference instrumentation and Phoenix (Lecture Notes Part 12, slide 140). 📦

Required packages: uv pip install openinference-instrumentation-google-adk arize-phoenix-otel
Phoenix UI       : uv pip install arize-phoenix, then 'phoenix serve' (or docker run -p 6006:6006 arizephoenix/phoenix)

Run: python obs6_openinference.py [local|phoenix|hide|all]
  local   : prints OpenInference spans (name · span.kind · llm.* attributes) with an in-memory exporter (no Phoenix)
  phoenix : sends to a running Phoenix (http://localhost:6006) with phoenix.otel.register()
  hide    : compares with content hidden via OPENINFERENCE_HIDE_INPUTS/OUTPUTS (OpenInference records content by default)
'all' runs only local and hide.
"""
import asyncio
import json
import os
import subprocess
import sys

import _path  # noqa: F401
from _obs import print_span_tree, run_turn, section, weather_agent

try:
    from openinference.instrumentation.google_adk import GoogleADKInstrumentor
except ImportError:
    print("📦 openinference-instrumentation-google-adk is not installed:")
    print("   uv pip install openinference-instrumentation-google-adk arize-phoenix-otel")
    sys.exit(0)

OI_KEYS = ("openinference.span.kind", "llm.model_name", "llm.token_count.", "tool.name", "session.id",
           "agent.name", "input.value", "output.value")
PII = "20261234"
QUESTION = f"My student ID is {PII}. Tell me the weather in Seoul"


def local():
    section("local: running ADK with OpenInference instrumentation on (span names and attributes change)")
    from _obs import install_telemetry
    exporter, _ = install_telemetry()
    from opentelemetry import trace
    GoogleADKInstrumentor().instrument(tracer_provider=trace.get_tracer_provider())
    asyncio.run(run_turn(weather_agent(), "Tell me the weather in Seoul"))
    spans = exporter.get_finished_spans()
    print_span_tree(spans, attrs=list(OI_KEYS), width=50)
    kinds = sorted({s.attributes.get("openinference.span.kind", "-") for s in spans})
    print(f"\n  span.kind: {kinds} — CHAIN(invocation) > AGENT > LLM · TOOL")
    print("  ADK default (gen_ai.usage.input_tokens) ↔ OpenInference (llm.token_count.prompt) — same value, different name")
    GoogleADKInstrumentor().uninstrument()


def _child_hide():
    from _obs import install_telemetry
    exporter, _ = install_telemetry()
    from opentelemetry import trace
    GoogleADKInstrumentor().instrument(tracer_provider=trace.get_tracer_provider())
    asyncio.run(run_turn(weather_agent(), QUESTION, show=False))
    spans = exporter.get_finished_spans()
    leak = sorted({s.name for s in spans if any(PII in str(v) for v in s.attributes.values())})
    print(json.dumps({"leak": leak}, ensure_ascii=False))


def hide():
    section(f"hide: does the student ID ({PII}) remain in OpenInference spans?")
    for label, extra in [("default", {}), ("HIDE_INPUTS·OUTPUTS·MESSAGES=true",
                                        {"OPENINFERENCE_HIDE_INPUTS": "true", "OPENINFERENCE_HIDE_OUTPUTS": "true",
                                         "OPENINFERENCE_HIDE_INPUT_MESSAGES": "true",
                                         "OPENINFERENCE_HIDE_OUTPUT_MESSAGES": "true"})]:
        env = {**os.environ, "_OBS_CHILD": "1", "PYTHONIOENCODING": "utf-8", **extra}
        out = subprocess.run([sys.executable, __file__], env=env, capture_output=True, text=True, encoding="utf-8")
        line = [ln for ln in out.stdout.splitlines() if ln.startswith("{")]
        leak = json.loads(line[-1])["leak"] if line else ["(run failed)"]
        print(f"  {label:<34} → {'leaked ✗ ' + ', '.join(leak) if leak else 'safe ✓'}")
    print("\n  ADK's built-in instrumentation defaults to 'no content'; OpenInference defaults to 'record content' — always check before production")


def phoenix():
    section("phoenix: sending to Phoenix (phoenix serve must be running)")
    from phoenix.otel import register
    tp = register(project_name="adk-obs-lab", endpoint=os.getenv("PHOENIX_COLLECTOR_ENDPOINT",
                                                                  "http://localhost:6006/v1/traces"))
    GoogleADKInstrumentor().instrument(tracer_provider=tp)
    asyncio.run(run_turn(weather_agent(), "Tell me the weather in Seoul"))
    tp.force_flush()
    print("  http://localhost:6006 → project adk-obs-lab → check the AGENT > LLM · TOOL tree in the Traces tab")


ITEMS = {"local": local, "hide": hide, "phoenix": phoenix}

if __name__ == "__main__":
    if os.getenv("_OBS_CHILD"):
        _child_hide()
        sys.exit(0)
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which == "all":
        local()
        hide()
    else:
        ITEMS[which]()

"""obs2 — Recording content (prompts · responses · tool args) and personal data (Lecture Notes Part 12, slide 138). 🟢 Runs without an LLM.

Run: python obs2_content_capture.py [modes|pii|all]
  modes : compares which 'content' attributes are attached to spans for each OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT value
  pii   : checks, per mode, whether a student ID entered by the user leaks into spans

Environment variables are read once when ADK starts, so a new child process is launched for each mode.
"""
import asyncio
import json
import os
import subprocess
import sys

import _path  # noqa: F401
from _obs import section

CONTENT_KEYS = ("gen_ai.input.messages", "gen_ai.output.messages", "gen_ai.system_instructions",
                "gen_ai.tool.call.arguments", "gen_ai.tool.call.result")
PII = "20261234"
QUESTION = f"My student ID is {PII}. Tell me the weather in Seoul"
MODES = ["", "NO_CONTENT", "EVENT_ONLY", "SPAN_ONLY", "SPAN_AND_EVENT"]


def child() -> None:
    """Child process: runs one turn and prints a summary of span attributes as JSON."""
    from _obs import install_telemetry, run_turn, weather_agent
    exporter, _ = install_telemetry()
    asyncio.run(run_turn(weather_agent(), QUESTION, show=False))
    spans = exporter.get_finished_spans()
    found = sorted({k for s in spans for k in s.attributes if k in CONTENT_KEYS})
    leak = [s.name for s in spans if any(PII in str(v) for v in s.attributes.values())]
    sample = next((str(s.attributes["gen_ai.input.messages"]) for s in spans
                   if "gen_ai.input.messages" in s.attributes), "")
    print(json.dumps({"found": found, "leak": leak, "sample": sample[:90]}, ensure_ascii=False))


def run_mode(mode: str) -> dict:
    env = {**os.environ, "_OBS_CHILD": "1", "PYTHONIOENCODING": "utf-8"}
    env.pop("OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT", None)
    if mode:
        env["OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT"] = mode
    out = subprocess.run([sys.executable, __file__], env=env, capture_output=True, text=True, encoding="utf-8")
    last = [ln for ln in out.stdout.splitlines() if ln.startswith("{")]
    if not last:
        print(out.stdout[-1500:], out.stderr[-1500:])
        raise SystemExit(1)
    return json.loads(last[-1])


RESULTS: dict[str, dict] = {}


def results() -> dict[str, dict]:
    if not RESULTS:
        for m in MODES:
            RESULTS[m] = run_mode(m)
    return RESULTS


def modes() -> None:
    section("modes: content attributes attached to spans per capture mode")
    for m, r in results().items():
        label = m or "(not set)"
        print(f"  {label:<15} → {', '.join(k.replace('gen_ai.', '') for k in r['found']) or 'no content (metadata only)'}")
    print("\n  Default (empty = NO_CONTENT): only model · tokens · tool names remain; conversation content is not kept")
    print("  EVENT_ONLY (true means the same): content goes out only as log events, not on spans (requires a LoggerProvider)")
    sample = results()["SPAN_ONLY"]["sample"]
    print(f"  SPAN_ONLY example: gen_ai.input.messages = {sample}…")


def pii() -> None:
    section(f"pii: does the student ID ({PII}) entered by the user leak into spans?")
    for m, r in results().items():
        label = m or "(not set)"
        status = f"leaked ✗ ({', '.join(sorted(set(r['leak'])))})" if r["leak"] else "safe ✓"
        print(f"  {label:<15} → {status}")
    print("\n  Operating principle: NO_CONTENT by default. If content is truly needed, send it to a separate access-controlled store")
    print("  and block personal data at the input stage (Part 7 callback guardrails, Part 14 Lab step 3)")


ITEMS = {"modes": modes, "pii": pii}

if __name__ == "__main__":
    if os.getenv("_OBS_CHILD"):
        child()
        sys.exit(0)
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for k, fn in ITEMS.items():
        if which in (k, "all"):
            fn()

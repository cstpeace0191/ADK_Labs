"""Checking the agents-cli project's OpenTelemetry locally (Lecture Notes Part 13, slide 154). 🟢 Runs without a key · network.

Run (from the part13_agents_cli folder): python telemetry/trace_local.py

- Uses root_agent from app/agent.py as-is, but swaps only the model for a fake model that answers from a script, with tools offline (AGENT_OFFLINE=1)
- Checks that the same span tree as the deployed server appears (invoke_workflow > invoke_agent > generate_content · execute_tool)
- Checks that gen_ai.agent.name matches root_agent_name in the manifest — if not, you can't find the trace by name in the console
- Lists the telemetry environment variables that the deployment config (Terraform) turns on
"""
import asyncio
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(PROJECT.parent))      # ADK_Labs (common)
sys.path.insert(0, str(PROJECT))             # app package
os.environ["AGENT_OFFLINE"] = "1"
import common.bootstrap  # noqa: E402,F401
from common.telemetry_util import fake_llm, install_telemetry, print_span_tree  # noqa: E402

EXPORTER, _ = install_telemetry(service_name="agents-cli-workflow")   # = OTEL_SERVICE_NAME in Terraform

# values that agents-cli-workflow/deployment/terraform/single-project/service.tf puts into Cloud Run (generated 2026-11)
DEPLOY_ENV = [
    ("OTEL_SERVICE_NAME", "agents-cli-workflow", "service.name of traces · metrics"),
    ("GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY", "true", "fast_api_app.py → get_fast_api_app(otel_to_cloud=True)"),
    ("OTEL_SEMCONV_STABILITY_OPT_IN", "gen_ai_latest_experimental", "record with the latest GenAI semantic conventions"),
    ("OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT", "NO_CONTENT", "no conversation content in spans · logs"),
    ("ADK_CAPTURE_MESSAGE_CONTENT_IN_SPANS", "false", "no content in legacy spans either"),
    ("OTEL_INSTRUMENTATION_GENAI_COMPLETION_HOOK", "upload", "conversation bodies are uploaded separately →"),
    ("OTEL_INSTRUMENTATION_GENAI_UPLOAD_BASE_PATH", "gs://<logs bucket>/completions", "GCS (jsonl), access-controlled"),
]


def manifest_root_name() -> str:
    text = (PROJECT / "agents-cli-manifest.yaml").read_text(encoding="utf-8")
    m = re.search(r"root_agent_name:\s*['\"]?([\w-]+)", text)
    return m.group(1) if m else "?"


async def main():
    from google.adk.runners import InMemoryRunner
    from google.genai import types

    from app.agent import root_agent

    agent = root_agent.model_copy(update={"model": fake_llm(
        [("get_weather", {"location": "Seoul"}), "Seoul is sunny right now (offline sample value)."])})
    runner = InMemoryRunner(agent=agent, app_name="app")
    s = await runner.session_service.create_session(app_name="app", user_id="u1")
    msg = types.Content(role="user", parts=[types.Part(text="Tell me the weather in Seoul")])
    async for ev in runner.run_async(user_id="u1", session_id=s.id, new_message=msg):
        if ev.is_final_response() and ev.content and ev.content.parts:
            print("  [agent]", "".join(p.text or "" for p in ev.content.parts))

    spans = EXPORTER.get_finished_spans()
    print("\n=== span tree (the shape seen in Cloud Trace on the deployed server) ===")
    print_span_tree(spans)
    names = {s.attributes.get("gen_ai.agent.name") for s in spans} - {None}
    want = manifest_root_name()
    print(f"\n  gen_ai.agent.name = {sorted(names)} · manifest root_agent_name = {want} → "
          f"{'match ✓' if want in names else 'mismatch ✗ (fix agent.py and the manifest together)'}")
    print("\n=== telemetry env vars turned on by the deployment config (service.tf) ===")
    for k, v, why in DEPLOY_ENV:
        print(f"  {k:<46} {v:<30} {why}")


if __name__ == "__main__":
    asyncio.run(main())

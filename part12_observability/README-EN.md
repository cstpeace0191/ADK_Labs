# part12_observability — Part 12. Observability

> Pairs with the lecture notes **Part 12 · 12. Observability** (slides 130–142).
> Trace back **why** an agent behaved the way it did using Traces · Metrics · Logs.
> Run and compare OpenTelemetry (built into ADK) · OpenMetrics (metrics exposition format) · OpenInference (AI-specific Trace conventions) yourself.

**obs1–obs4 run 🟢 without an LLM** (no Gemini key required). A fake model for the labs (`_obs.FakeLlm`) subclasses `BaseLlm` and
takes the place of the real model, so the `generate_content` spans and token metrics that ADK produces look exactly the same as when using Gemini.
(The `before_model_callback` approach from Appendix A skips the model call itself, so these spans are not produced.)

## Running

From the `ADK_Labs/part12_observability` folder:

```bash
uv run run_all.py --quiet                 # Run all offline labs and show only the summary
uv run obs1_span_tree.py tree             # Run a single item (runs all if no item is given)
```

Optional labs (📦) require installing packages separately. They do not change the lab environment (`uv.lock`), so install them only if you need them.

```bash
uv pip install opentelemetry-exporter-otlp-proto-http        # obs5 (also included in google-adk[otel])
uv pip install opentelemetry-exporter-prometheus             # obs4 prometheus
uv pip install openinference-instrumentation-google-adk arize-phoenix-otel   # obs6
```

## Slide ↔ Lab Map

| Slide | Script · item | What to check |
|---|---|---|
| 133 OpenTelemetry architecture | `obs1_span_tree.py tree` · `obs5_otlp_export.py` | If you register a provider first, ADK does not overwrite it · choose the destination by swapping only the exporter |
| 134 ADK span tree | `obs1_span_tree.py tree` · `legacy` | `invoke_workflow > invoke_agent > generate_content · execute_tool` / legacy (v1) is `invocation > … > call_llm` |
| 135 GenAI attributes | `obs1_span_tree.py attrs` | `gen_ai.usage.input_tokens` · `gen_ai.tool.name` · `gen_ai.conversation.id` … |
| 136 ADK built-in metrics | `obs3_metrics.py builtin` · `custom` | Metric names · types · dimensions / adding your own metric (`lab.tool.errors`) via a Plugin |
| 137 Turning on observability | `obs_agent/` (🔑) · `obs5_otlp_export.py` (📦) | `adk web` Trace tab · `OTEL_EXPORTER_OTLP_ENDPOINT` · `--otel_to_cloud` |
| 138 Content capture · personal data | `obs2_content_capture.py modes` · `pii` | No content by default · with `SPAN_ONLY`, the student ID remains in the span |
| 139 OpenMetrics | `obs4_openmetrics.py text` · `serve` · `prometheus` (📦) | Naming rules (`_seconds` · `_total` · `_bucket`) and `# EOF` · `/metrics` scrape |
| 140 OpenInference · Phoenix | `obs6_openinference.py local` · `hide` · `phoenix` (📦) | `openinference.span.kind` · `llm.token_count.*` · records content by default |
| 142 Lab | `run_all.py` | Summary of the results above |

## Files

```text
part12_observability/
├── _obs.py                    # Common: FakeLlm · weather_agent · run_turn (+ re-exports common/telemetry_util.py)
├── obs1_span_tree.py          # Span tree · gen_ai attributes · schema v1/v2 comparison
├── obs2_content_capture.py    # Comparison of OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT modes · personal data leak check
├── obs3_metrics.py            # ADK built-in metrics · adding user metrics via a Plugin
├── obs4_openmetrics.py        # OpenMetrics text · /metrics server · official Prometheus exporter
├── obs5_otlp_export.py        # OTLP/HTTP export (Jaeger · Phoenix · Collector), --selftest receiver
├── obs6_openinference.py      # OpenInference instrumentation · export to Phoenix · hiding content
├── obs_agent/agent.py         # For checking adk web · --otel_to_cloud (🔑 Gemini)
└── run_all.py

../common/telemetry_util.py    # install_telemetry · print_span_tree · to_openmetrics (shared with Part 14 lab step 7)
```

## Try It Yourself (🔑 · 🐳)

```bash
# 1) adk web Trace tab: after asking a question, events on the right → span tree in the Trace tab
adk web --port 8000

# 2) Send to Jaeger (Docker): the ADK server attaches an OTLP exporter with environment variables alone (📦 exporter install required)
docker run --rm -p 16686:16686 -p 4318:4318 jaegertracing/all-in-one
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318 OTEL_SERVICE_NAME=obs-lab adk web --port 8000
#    → service=obs-lab at http://localhost:16686

# 3) Scrape with Prometheus: keep obs4_openmetrics.py serve running and in prometheus.yml
#    scrape_configs: [{job_name: adk, static_configs: [{targets: ['127.0.0.1:9464']}]}]

# 4) Phoenix: uv pip install arize-phoenix && phoenix serve  →  uv run obs6_openinference.py phoenix
```

In PowerShell, set environment variables first, e.g. `$env:OTEL_EXPORTER_OTLP_ENDPOINT="http://localhost:4318"`.

## Verified Versions and Caveats

- Run and verified on google-adk **2.14.0** (lab venv) (2026-11-12). opentelemetry-sdk 1.45.2.
  Optional packages: opentelemetry-exporter-otlp-proto-http 1.45.2 · opentelemetry-exporter-prometheus 0.66b2 ·
  openinference-instrumentation-google-adk 1.1.3 · arize-phoenix-otel 0.17.3.
- **Schema version**: the 2.14 default (v2) follows the OTel GenAI conventions (`invoke_workflow` root, no `call_llm`).
  With `ADK_TELEMETRY_SCHEMA_VERSION_OPT_IN=1` you get the previous format (`invocation` · `call_llm`), which is also what the global google-adk 2.6.3 looks like.
  v1 may be removed after 2027-03-31.
- **2.6.3** does not have the `gen_ai.client.inference.usage.*` counters or `gen_ai.invoke_workflow.duration` (the other metrics are the same).
- `gen_ai.*` names follow the OpenTelemetry GenAI semantic conventions. These conventions are still in the Development stage, so names may change.
- When OpenInference instrumentation is enabled, spans with OpenInference names (`invocation [app]` · `agent_run [agent]` · `call_llm`) are created instead of ADK's default spans.

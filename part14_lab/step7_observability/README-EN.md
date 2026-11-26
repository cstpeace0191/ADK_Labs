# step7_observability — Step 7: Adding Observability to the Academic Agent

> Pairs with **Part 14, slide 159 "Lab Step 7"** of the lecture notes; the concepts are covered in **Part 12 Observability (slides 130–142)**.

Observes step 4 (routing workflow) and step 5 (HITL + Retry) with OpenTelemetry **without modifying any code**.
The agent code is left as-is; only a TracerProvider · MeterProvider are registered before running (`common/telemetry_util.install_telemetry`).

## Running (🟢 no key)

From the `part14_lab` folder:

```bash
uv run run_lab.py 7
```

## What to Check

| # | Output | Meaning |
|---|---|---|
| ① | `invoke_workflow academic_workflow > invoke_node guard_input · classify_intent · grade_lookup` | 1 request = 1 trace, one span per Graph node |
| ② | Execution count · average latency per node | `fetch_registrar 3 times` = external API retries are visible as spans · find the slowest node |
| ③ | Last node per request | Where intent classification (`classify_intent`) sent it = route distribution |
| ④ | Personal data audit | Resident registration number · student ID patterns must not be in span attributes (`guard_input` blocks them, and the default configuration does not record content) |
| ⑤ | `gen_ai_invoke_workflow_duration_seconds_count/sum` | What the same numbers look like when Prometheus scrapes them from `/metrics` (OpenMetrics) |

## Going Further

- Applying the same approach to steps 1–3 (LLM agents) adds `generate_content` spans and token metrics (🔑).
- Running step 3 with `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=SPAN_ONLY` leaves the prompt in the span — see why ④ is needed.
- Sending to Jaeger · Phoenix: [`../../part12_observability/obs5_otlp_export.py`](../../part12_observability/README-EN.md)

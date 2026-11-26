"""Lab step 7: Observability — observing the step 4·5 academic workflows with OpenTelemetry. 🟢 Runs without a key.

Connects the Lecture Notes Part 14 'Lab step 7' slide with Part 12 Observability (130–142).
What to check
  ① 1 request = 1 trace: invoke_workflow > invoke_node (per node) tree
  ② run count · average latency per node → find slow nodes
  ③ the final node (route) per request → where intent classification sent it
  ④ personal-data audit: did student IDs · resident numbers remain in span attributes?
  ⑤ workflow latency metrics as OpenMetrics text (the shape Prometheus scrapes)
"""
from __future__ import annotations

import re
from collections import defaultdict

from common.runner_util import Session
from common.telemetry_util import install_telemetry, print_span_tree, to_openmetrics

LOGIN = {"user:student_id": "S001", "user:name": "Kim Chulsoo"}
QUESTIONS = ["Show me all my grades", "What's my grade in CS101?", "Tell me my courses this semester",
             "Look it up with resident number 900101-1234567"]
PII_PATTERNS = [re.compile(r"\d{6}-\d{7}"), re.compile(r"\b20\d{6}\b")]   # resident number · 8-digit student ID

EXPORTER, READER = install_telemetry(service_name="academic-lab")


def _by_trace(spans):
    groups = defaultdict(list)
    for s in spans:
        groups[s.context.trace_id].append(s)
    return sorted(groups.values(), key=lambda g: min(s.start_time for s in g))


async def observe() -> dict:
    from step4_workflow.agent import root_agent as step4_root
    from step5_hitl_retry.agent import root_agent as step5_root

    EXPORTER.clear()
    for q in QUESTIONS:
        await Session(step4_root, app_name="lab", state=LOGIN, verbose=False).send(q)
    chat = Session(step5_root, app_name="lab", state=LOGIN, verbose=False)
    r = await chat.send("I want to drop AI201")          # external API retries → waiting for approval
    if r.pending:
        await chat.resume_input(r.pending, {"confirm": False, "reason": "not dropping since this is an observability lab"})

    spans = EXPORTER.get_finished_spans()
    traces = _by_trace(spans)

    print("\n  ① 1 request = 1 trace (CS101 grade question)")
    print_span_tree(traces[1])

    print("\n  ② run count · average latency per node")
    stat = defaultdict(list)
    for s in spans:
        if s.name.startswith("invoke_node "):
            stat[s.name.split(" ", 1)[1]].append((s.end_time - s.start_time) / 1e6)
    for name, ms in sorted(stat.items(), key=lambda kv: -sum(kv[1]) / len(kv[1])):
        print(f"     {name:<18} {len(ms):>2}x  avg {sum(ms) / len(ms):7.2f} ms")

    print("\n  ③ final node per request (route)")
    labels = QUESTIONS + ["drop AI201 (approval request)", "drop AI201 (resumed after denial)"]
    for label, group in zip(labels, traces):
        nodes = [s for s in sorted(group, key=lambda s: s.end_time) if s.name.startswith("invoke_node ")]
        last = nodes[-1].name.split(" ", 1)[1] if nodes else "-"
        print(f"     {label:<34} → {last}")

    leaks = [s.name for s in spans for v in s.attributes.values() if any(p.search(str(v)) for p in PII_PATTERNS)]
    print(f"\n  ④ personal-data audit: checked attributes of {len(spans)} spans → {'leaked ✗ ' + ', '.join(leaks) if leaks else 'no leaks ✓'}")

    print("\n  ⑤ OpenMetrics (workflow latency)")
    body = to_openmetrics(READER.get_metrics_data(), only_prefix="gen_ai.invoke_workflow.duration")
    for line in body.splitlines():
        if "_count" in line or "_sum" in line or line.startswith("# TYPE") or line == "# EOF":
            print("     " + line)
    return {"traces": len(traces), "spans": len(spans), "nodes": dict((k, len(v)) for k, v in stat.items()),
            "leaks": leaks}

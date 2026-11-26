"""obs5 — Sending spans to a backend (Jaeger · Phoenix · Collector) via OTLP (Lecture Notes Part 12, slides 133 · 137). 📦

Required package: uv pip install opentelemetry-exporter-otlp-proto-http   (or google-adk[otel])

Run: python obs5_otlp_export.py [--endpoint URL] [--selftest]
  --endpoint : OTLP/HTTP traces address (default http://localhost:4318/v1/traces)
               Jaeger  : docker run --rm -p 16686:16686 -p 4318:4318 jaegertracing/all-in-one
               Phoenix : default http://localhost:6006/v1/traces
  --selftest : check without a backend. This script starts a small receiver on port 4318 and counts the requests it gets.

adk web · adk api_server · agents-cli servers register the same exporter themselves (google.adk.telemetry.setup)
as long as the OTEL_EXPORTER_OTLP_ENDPOINT env var is set. Scripts that use the Runner directly attach it in code, like this file.
"""
import asyncio
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import _path  # noqa: F401
from _obs import install_telemetry, print_span_tree, run_turn, section, trace_ids, weather_agent

try:
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
except ImportError:
    print("📦 opentelemetry-exporter-otlp-proto-http is not installed: uv pip install opentelemetry-exporter-otlp-proto-http")
    sys.exit(0)
from opentelemetry.sdk.trace.export import BatchSpanProcessor

ENDPOINT = sys.argv[sys.argv.index("--endpoint") + 1] if "--endpoint" in sys.argv else "http://localhost:4318/v1/traces"
RECEIVED: list[int] = []


class _Receiver(BaseHTTPRequestHandler):
    """Fake OTLP receiver for --selftest: records only the size of the POST /v1/traces body (protobuf)."""

    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length", 0))
        self.rfile.read(n)
        RECEIVED.append(n)
        self.send_response(200)
        self.send_header("Content-Type", "application/x-protobuf")
        self.end_headers()

    def log_message(self, *a):
        pass


def main():
    srv = None
    if "--selftest" in sys.argv:
        srv = ThreadingHTTPServer(("127.0.0.1", 4318), _Receiver)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
    section(f"OTLP/HTTP → {ENDPOINT}" + ("  (selftest receiver)" if srv else ""))
    processor = BatchSpanProcessor(OTLPSpanExporter(endpoint=ENDPOINT))
    exporter, _ = install_telemetry(service_name="obs-lab", span_processors=[processor])
    asyncio.run(run_turn(weather_agent(), "Tell me the weather in Seoul"))
    processor.force_flush()                          # send the spans left in the batch now
    spans = exporter.get_finished_spans()
    print_span_tree(spans)
    tid = next(iter(trace_ids(spans)))
    print(f"\n  sent {len(spans)} spans · trace_id {tid}")
    if srv:
        print(f"  the receiver got {len(RECEIVED)} request(s) · {sum(RECEIVED)} bytes (protobuf)")
        srv.shutdown()
    else:
        print("  Jaeger: search service=obs-lab at http://localhost:16686 · Phoenix: http://localhost:6006")


if __name__ == "__main__":
    main()

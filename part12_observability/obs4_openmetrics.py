"""obs4 — Exposing agent metrics in OpenMetrics format (Lecture Notes Part 12, slide 139). 🟢 Runs without an LLM.

Run: python obs4_openmetrics.py [text|serve|prometheus|all]
  text       : converts ADK metrics to OpenMetrics text and prints it (no extra packages, uses _obs.to_openmetrics)
  serve      : exposes them at http://127.0.0.1:9464/metrics → imitate a 'scrape' with a browser or curl
               (--seconds N: exit after N seconds; by default until Ctrl+C)
  prometheus : does the same with the official exporter (opentelemetry-exporter-prometheus) 📦
               Install: uv pip install opentelemetry-exporter-prometheus
'all' runs only text (choose serve · prometheus yourself).
"""
import asyncio
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import _path  # noqa: F401
from _obs import install_telemetry, run_turn, section, to_openmetrics, weather_agent

MODE = sys.argv[1] if len(sys.argv) > 1 else "all"
PORT = 9464
CONTENT_TYPE = "application/openmetrics-text; version=1.0.0; charset=utf-8"

if MODE == "prometheus":
    try:
        from opentelemetry.exporter.prometheus import PrometheusMetricReader
    except ImportError:
        print("📦 opentelemetry-exporter-prometheus is not installed: uv pip install opentelemetry-exporter-prometheus")
        sys.exit(0)
    _, READER = install_telemetry(metric_reader=PrometheusMetricReader())
else:
    _, READER = install_telemetry()


async def traffic():
    await run_turn(weather_agent(), "Tell me the weather in Seoul", show=False)
    await run_turn(weather_agent([("get_weather", {"city": "Busan"}), "Busan is cloudy"]), "What about Busan?", show=False)


def text():
    section("text: ADK metrics → OpenMetrics text (partial: tokens · agent latency · tool latency)")
    asyncio.run(traffic())
    body = to_openmetrics(READER.get_metrics_data())
    keep = ("gen_ai_client_inference_usage_input_tokens", "gen_ai_invoke_agent_duration_seconds",
            "gen_ai_execute_tool_duration_seconds", "# EOF")
    for line in body.splitlines():
        if any(k in line for k in keep):
            print("  " + line.replace(',otel_scope_name="gcp.vertex.agent"', ""))
    print("\n  Rules: dot (.) in names → underscore (_), unit s → _seconds, Counter → _total, histogram → _bucket/_count/_sum")
    print("  The document must end with '# EOF' — a notable difference between the Prometheus exposition format and OpenMetrics")


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        if self.path != "/metrics":
            self.send_error(404)
            return
        body = to_openmetrics(READER.get_metrics_data()).encode()
        self.send_response(200)
        self.send_header("Content-Type", CONTENT_TYPE)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print(f"  scrape ← {self.client_address[0]} {self.requestline}")


def _seconds() -> float | None:
    if "--seconds" in sys.argv:
        return float(sys.argv[sys.argv.index("--seconds") + 1])
    return None


def serve():
    section(f"serve: http://127.0.0.1:{PORT}/metrics")
    asyncio.run(traffic())
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"  curl http://127.0.0.1:{PORT}/metrics  or open it in a browser")
    print("  For Prometheus, put targets: ['127.0.0.1:9464'] in scrape_configs (see README)")
    try:
        limit = _seconds()
        t0 = time.time()
        while limit is None or time.time() - t0 < limit:
            time.sleep(0.2)
    except KeyboardInterrupt:
        pass
    srv.shutdown()


def prometheus():
    section(f"prometheus: exposing http://127.0.0.1:{PORT}/metrics with the official exporter")
    from prometheus_client import start_http_server
    asyncio.run(traffic())
    start_http_server(PORT, addr="127.0.0.1")
    print(f"  curl -H 'Accept: application/openmetrics-text' http://127.0.0.1:{PORT}/metrics")
    try:
        limit = _seconds()
        t0 = time.time()
        while limit is None or time.time() - t0 < limit:
            time.sleep(0.2)
    except KeyboardInterrupt:
        pass


ITEMS = {"text": text, "serve": serve, "prometheus": prometheus}

if __name__ == "__main__":
    if MODE == "all":
        text()
    else:
        ITEMS[MODE]()

"""Lecture Notes Part 7, slide 89 Plugin: a bundle of callbacks applied to the whole app (BasePlugin).

Instead of repeating logging/policy callbacks for every agent, register it once in Runner(plugins=[...]).
"""
import time

from google.adk.plugins import BasePlugin


class AuditPlugin(BasePlugin):
    def __init__(self):
        super().__init__(name="audit")
        self.log: list[dict] = []
        self._t0: dict[str, float] = {}

    async def before_tool_callback(self, *, tool, tool_args, tool_context):
        self._t0[tool_context.function_call_id] = time.perf_counter()
        print(f"   [audit] ▶ {tool.name} args={tool_args}")
        return None

    async def after_tool_callback(self, *, tool, tool_args, tool_context, result):
        ms = (time.perf_counter() - self._t0.pop(tool_context.function_call_id, time.perf_counter())) * 1000
        self.log.append({"tool": tool.name, "args": tool_args, "result": result, "ms": round(ms, 1)})
        print(f"   [audit] ◀ {tool.name} {ms:.1f}ms result={result}")
        return None

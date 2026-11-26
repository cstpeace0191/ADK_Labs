"""Runs all Part 12 observability labs (without an LLM). Runs the 4 offline scripts and summarizes the results.

Run: python run_all.py          # see all output
      python run_all.py --quiet  # see the summary only
obs5 (OTLP) · obs6 (OpenInference) produce meaningful output only when the optional packages are installed (otherwise they only print install instructions).
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = [["obs1_span_tree.py", "all"], ["obs2_content_capture.py", "all"], ["obs3_metrics.py", "all"],
           ["obs4_openmetrics.py", "text"], ["obs5_otlp_export.py", "--selftest"], ["obs6_openinference.py", "all"]]


def main() -> int:
    try:  # UTF-8 output on the Windows console
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    quiet = "--quiet" in sys.argv
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    results = []
    for cmd in SCRIPTS:
        proc = subprocess.run([sys.executable, *cmd], cwd=HERE, env=env, capture_output=True, text=True,
                              encoding="utf-8")
        optional = "📦" in proc.stdout
        results.append((cmd[0], proc.returncode, optional))
        if not quiet or proc.returncode != 0:
            print(proc.stdout[-4000:], proc.stderr[-2000:] if proc.returncode else "", sep="\n")
    print("\n=== Part 12 observability lab summary ===")
    for name, code, optional in results:
        tag = "OK  " if code == 0 else "FAIL"
        print(f"  {tag} {name}" + ("  (optional package missing → only install instructions printed)" if optional else ""))
    return 0 if all(code == 0 for _, code, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())

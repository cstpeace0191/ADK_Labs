"""When a script runs, add the lab root (the common package) to the import path and load .env."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common.bootstrap  # noqa: E402,F401

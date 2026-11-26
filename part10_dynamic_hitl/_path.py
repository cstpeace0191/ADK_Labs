"""When running a script, adds the lab root (common package) to the import path and loads .env."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common.bootstrap  # noqa: E402,F401

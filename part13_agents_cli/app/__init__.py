"""The agent package of the agents-cli project. The adk server looks for `app` (App) or `root_agent` in this package."""
from . import agent  # noqa: F401  (so that adk web/run can find app.agent.root_agent)
from .agent import app

__all__ = ["app"]

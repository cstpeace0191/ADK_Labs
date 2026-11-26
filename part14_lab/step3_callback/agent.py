"""Lab step 3: Callbacks — a guardrail blocking student IDs and personal information + tool argument validation.

Uses the step 2 agent's model, instruction, and tools as-is and only adds callbacks.
"""
from google.adk import Agent
from step2_tools.agent import root_agent as step2

from .guardrails import block_pii, validate_course_code

root_agent = Agent(
    name="academic_guarded",
    model=step2.model,
    description=step2.description,
    instruction=step2.instruction,
    tools=list(step2.tools),
    before_model_callback=block_pii,
    before_tool_callback=validate_course_code,
)

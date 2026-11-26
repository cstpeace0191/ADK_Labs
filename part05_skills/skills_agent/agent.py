"""Lecture Notes Part 5 Skills for ADK Agents (slides 59 · 63-67): Skills for ADK agents — expert knowledge an agent loads only when needed.

The three stages of progressive disclosure (slides 58 · 59):
  Discovery  = L1 metadata     : name · description in the SKILL.md frontmatter → always exposed (list_skills)
  Activation = L2 instructions : SKILL.md body (step-by-step instructions)       → load_skill
  Execution  = L3 resources    : scripts/ · references/ · assets/                → run_skill_script · load_skill_resource

Skill folder layout (slides 59 · 63): skills/weather-report/
  SKILL.md                     YAML frontmatter (name, description, metadata) + step-by-step instructions
  scripts/outdoor_rule.py      deterministic code: outdoor activity decision (same input → same result)
  references/rules.md          domain rules, exception-handling manual (heat/cold waves, lookup failures)
  assets/briefing_template.md  reusable template (output format)

Runtime behavior in ADK (slides 66 · 67, based on google-adk 2.6.3):
  - additional_tools are exposed only if their names are listed in the skill frontmatter's metadata.adk_additional_tools,
    and only after that skill has been activated with load_skill (if omitted, the model makes up answers without the tool).
  - run_skill_script requires a code_executor. The lab uses UnsafeLocalCodeExecutor (runs in the current process).
    In production, use a sandboxed executor (e.g. VertexAiCodeExecutor, a container/GKE executor). Default script_timeout=300 seconds.
Rules: name is lowercase kebab-case, at most 64 characters, folder name = name, description at most 1024 characters.
Docs: https://adk.dev/skills/
"""
import os
import pathlib

from google.adk import Agent
from google.adk.code_executors import UnsafeLocalCodeExecutor
from google.adk.skills import load_skill_from_dir, models
from google.adk.tools import skill_toolset

SKILLS_DIR = pathlib.Path(__file__).parent / "skills"
print(f"SKILLS_DIR={SKILLS_DIR}")
# ① File-system skill: SKILL.md + scripts/ · references/ · assets/
weather_skill = load_skill_from_dir(SKILLS_DIR / "weather-report")

# ② Code-defined skill: resources are kept in memory
greeting_skill = models.Skill(
    frontmatter=models.Frontmatter(
        name="greeting-skill",
        description="Greets students at the start of class. Use when asked for a greeting or welcome message.",
    ),
    instructions="Step 1: Read references/hello.txt. Step 2: Insert the student's name into that sentence and greet them.",
    resources=models.Resources(references={"hello.txt": "{name}, welcome to Week 10 of the Agentic AI course!"}),
)

WEATHER = {"Seoul": "Sunny, 18°C", "Busan": "Cloudy, 20°C", "Jeju": "Rain, 16°C", "Daegu": "Sunny, 35°C"}


def get_weather(city: str) -> dict:
    """Look up the current weather for a city.

    Args:
        city: City name (e.g. "Seoul")
    """
    if city in WEATHER:
        return {"status": "success", "city": city, "report": WEATHER[city]}
    return {"status": "error", "error_message": f"No information for {city}"}


skills = skill_toolset.SkillToolset(
    skills=[weather_skill, greeting_skill],
    additional_tools=[get_weather],           # exposed via the skill's metadata.adk_additional_tools
    code_executor=UnsafeLocalCodeExecutor(),  # for run_skill_script (lab only; use a sandbox in production)
    script_timeout=30,
)

root_agent = Agent(
    name="skill_user_agent",
    model=os.getenv("ADK_MODEL", "gemini-3.8-flash"),
    description="An agent that loads skills to do its work",
    instruction="You are an academic assistant. If a skill matches the request, load it first and then follow its instructions exactly.",
    tools=[skills],
)

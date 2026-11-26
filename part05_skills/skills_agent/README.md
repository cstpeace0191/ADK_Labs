# skills_agent — Progressive Skill-Loading Agent Based on SkillToolset

A lab on the **Skills for ADK Agents** pattern, which does not put all the required expertise and instructions into the context at once, but loads them progressively (lazy loading) only when a request comes in.

---

## 1. How It Works

- **Entry point**: `root_agent` (`skill_user_agent`) in `agent.py`
- **Three-level skill loading (saves context)**:
  - **L1 (metadata)**: The frontmatter (`name`, `description`) of `SKILL.md` → exposed by default so the model can tell which skills exist (`list_skills`)
  - **L2 (body instructions)**: Only the body instructions (`instructions`) are loaded when the model calls `load_skill`
  - **L3 (external resources)**: Large data in references/, assets/, scripts/, etc. is loaded with `load_skill_resource` when needed
- **Skill composition**:
  1. **File-system-based skill (`weather-report`)**:
     - `skills/weather-report/SKILL.md`: frontmatter (name · description · `metadata.adk_additional_tools: [get_weather]`) + step-by-step instructions
     - `scripts/outdoor_rule.py`: outdoor activity decision (deterministic code, `run_skill_script`)
     - `references/rules.md`: exception rules for heat waves, cold waves, and lookup failures (`load_skill_resource`)
     - `assets/briefing_template.md`: announcement format template (`load_skill_resource`)
  2. **In-memory skill defined in code (`greeting-skill`)**:
     - A welcome-greeting skill defined directly as a `models.Skill` object
  3. **Dynamically added tools (`additional_tools=[get_weather]`)**:
     - Exposed only after the skill is activated via `load_skill`, and only if the name is listed in `metadata.adk_additional_tools` in `SKILL.md` (if omitted, the model makes up the weather)
  4. **Script execution (`code_executor=UnsafeLocalCodeExecutor()`, `script_timeout=30`)**:
     - For labs only. Production uses a sandboxed executor
- **Tool list (google-adk 2.6.3)**: `list_skills` · `load_skill` · `load_skill_resource` · `run_skill_script` (+ `search_skills` if you pass `registry=`). The latest 2.14 adds `unload_skill`, `discovery_mode`, and `lifecycle_config`.
- **Verify without an LLM**: `uv run skills_explorer.py` (in the part05_skills folder)

---

## 2. How to Run

Run from the `part05_skills` folder:

```bash
cd part05_skills

# 1. Run the script (demonstrates loading the greeting skill + weather skill)
uv run run_skills.py

# 2. Interactive terminal run
adk run skills_agent

# 3. Run the web dev UI
adk web --port 8000
```

### Example query and loading flow
```text
User: Please give a welcome greeting to student Kim Cheol-su
Agent: [calls load_skill('greeting-skill')]
Agent: [loads references/hello.txt]
Agent: Welcome to week 10 of the Agentic AI course, Kim Cheol-su!

User: Write the Seoul weather report following the report template
Agent: [calls load_skill('weather-report')]
Agent: [calls get_weather('서울')]
Agent: [outputs a sunny, 18°C weather briefing following the report template]
```

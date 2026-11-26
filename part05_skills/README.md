# part05_skills — Skills for ADK Agents

> Pairs with the lecture notes **Part 5 · 05. Skills for ADK Agents** (slides 57–74).
> SKILL.md · progressive disclosure · SkillToolset · google.adk.skills · Agents CLI skills

Covers **skills that ADK agents use at runtime** (SkillToolset). Installing and connecting the **skills that coding agents (Claude Code · Antigravity) use when building** ADK code (google-agents-cli-*, slides 68–73) is covered in [`../part13_agents_cli/coding_with_ai/`](../part13_agents_cli/coding_with_ai/README-EN.md).

---

## 1. Folder Structure

```text
part05_skills/
├── skills_agent/                    # SkillToolset agent (root_agent = skill_user_agent)
│   ├── agent.py                     # File skill + code skill + additional_tools + code_executor
│   └── skills/weather-report/
│       ├── SKILL.md                 # frontmatter (name · description · metadata.adk_additional_tools) + instructions
│       ├── scripts/outdoor_rule.py  # L3: deterministic code (run_skill_script)
│       ├── references/rules.md      # L3: exception rules (load_skill_resource)
│       └── assets/briefing_template.md
├── skills_explorer.py               # 🟢 Offline exploration of google.adk.skills (no LLM)
├── run_skills.py                    # 🔑 Skill agent runner
└── README-EN.md
```

## 2. Slides and Code

| Slides | Content | Code |
|---|---|---|
| 58–59 | Agent skills, the SKILL.md folder · L1→L2→L3 | `skills_agent/skills/weather-report/` |
| 62 | Coding tool Skills vs ADK Skills | This folder = ADK Skills; coding tool skills are in `part13_agents_cli/coding_with_ai/` |
| 63 | ADK Skills structure: connecting SkillToolset | `skills_agent/agent.py` |
| 64–65 | google.adk.skills module · `load_skill_from_dir()` processing flow · validation | `skills_explorer.py load` · `validate` |
| 66–67 | Runtime structure · behavior during execution (activation records, dynamic tool exposure) | `skills_explorer.py toolset` · `run_skills.py` |
| 72 | Installing ADK skills into a coding agent | `skills_explorer.py coding` (verify installation) |

## 3. Running (from the part05_skills folder)

```bash
cd part05_skills

# 🟢 Without an LLM: load · validate · tool exposure · coding agent skills
uv run skills_explorer.py                 # all
uv run skills_explorer.py validate        # load | validate | toolset | coding

# 🔑 Gemini key required: discover → activate → execute
uv run run_skills.py                      # weather | greeting | all
adk run skills_agent               # Terminal chat
adk web --port 8000                # Dev UI (check load_skill · get_weather calls in the Events tab)
```

## 4. What Each Script Shows

### 4.1 `uv run skills_explorer.py` — the skill machinery without an LLM (🟢 no key)

It calls `google.adk.skills` directly and prints the installed `google-adk` version, followed by four sections (or only the one you name: `load | validate | toolset | coding`).

| Section | What it prints | What to look for |
|---|---|---|
| `load` | **L1** `list_skills_in_dir`: each skill's `name`, description length, and `metadata` (frontmatter only).<br>**L2 + L3** `load_skill_from_dir`: instruction length plus the files in `references/`, `assets/`, and `scripts/`, and the first part of `rules.md`.<br>The `<available_skills>` XML the model sees, if this version has it, and which newer API names (`load_skills_from_dir`, …) are present or missing. | Progressive disclosure: L1 is small and always shown; L2/L3 are read only when needed. |
| `validate` | Five test skills built in a temp folder, each marked ✔ (loaded) or ✘ (exception type + message): valid · folder name ≠ name · uppercase/underscore · missing SKILL.md · description over 1,024 chars. | Invalid skills fail **at load time**, before the agent starts. |
| `toolset` | The tools `SkillToolset` gives the model **before** activation (`list_skills`, `load_skill`, `load_skill_resource`, `run_skill_script`) and **after** `weather-report` is recorded as activated in State (`… + get_weather`). It also reports whether `search_skills` / `unload_skill` / `discovery_mode` / `lifecycle_config` exist in this version. | `get_weather` appears only after activation, because SKILL.md lists it in `metadata.adk_additional_tools`. |
| `coding` | For each coding-agent skill folder (`~/.agents/skills`, `~/.claude/skills`, Antigravity App·IDE / CLI): its path and how many skills it holds, including how many are `google-agents-cli-*`, or `(not found)`. | Coding-agent skills use the same SKILL.md format, so the ADK loader can read them. |

Example (`toolset`):

```text
  Before activation: ['list_skills', 'load_skill', 'load_skill_resource', 'run_skill_script']
  State['_adk_activated_skill_skill_user_agent'] = ['weather-report']
  After activation : ['list_skills', 'load_skill', 'load_skill_resource', 'run_skill_script', 'get_weather']
```

### 4.2 `uv run run_skills.py` — the agent actually using skills (🔑 Gemini key)

It sends one message to `skill_user_agent` for each demo (`weather | greeting | all`) and prints every event as it streams:

- `[user] …`: the message sent
- `tool call: <name> {args}`: each tool the model calls
- `tool resp: <name> -> …`: the tool's result (first 160 characters)
- `state_delta: {…}`: State changes, such as the activation record `load_skill` writes
- `final: …`: the agent's final answer

| Demo | Message | Expected flow |
|---|---|---|
| `weather` | "Write a weather briefing for Seoul, Jeju, Daegu, and Gwangju. Are outdoor activities possible?" | `load_skill(weather-report)` → `get_weather` per city → `run_skill_script(outdoor_rule.py)` → `load_skill_resource(rules.md, briefing_template.md)` → one `[Weather Briefing]` block per city. Gwangju is not in the data, so it shows "No information". Daegu (35°C) is "Not allowed" and gets the indoor-class notice. |
| `greeting` | "Please give a welcome greeting to student Minsu Kim" | `load_skill(greeting-skill)` → `load_skill_resource(references/hello.txt)` → a greeting with the student's name filled in. |

The model decides the exact order and number of tool calls, so they can vary from run to run. The verdicts come from `outdoor_rule.py` and stay the same.

## 5. Notes for google-adk 2.6.3 (lab environment)

- Tools the model receives: `list_skills` · `load_skill` · `load_skill_resource` · `run_skill_script` (+ `search_skills` if you pass `registry=`).
  The latest 2.14 adds `unload_skill` and `SkillToolset(discovery_mode=…, lifecycle_config=…)`.
- Tools passed via `additional_tools` (`get_weather`) are exposed only after the skill is activated, and only if their names are listed in `metadata.adk_additional_tools` in SKILL.md. If you omit it, the model will make up the weather.
- `run_skill_script` works only when a `code_executor` is present. The lab uses `UnsafeLocalCodeExecutor` (current process); production uses a sandboxed executor.
- Skill rules: name must be lowercase kebab-case, 64 characters or fewer, **folder name = name**, description 1,024 characters or fewer (verify with `skills_explorer.py validate`).

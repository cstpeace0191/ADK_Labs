# part05_skills — Skills for ADK Agents

> 강의노트 **Part 5 · 05. Skills for ADK Agents** (슬라이드 57–74)와 짝을 이룬다.
> SKILL.md · 점진적 공개 · SkillToolset · google.adk.skills · Agents CLI 스킬

ADK 에이전트가 **실행 중에 쓰는 스킬**(SkillToolset)을 다룬다. 코딩 에이전트(Claude Code · Antigravity)가 ADK 코드를 **만들 때 쓰는 스킬**(google-agents-cli-*, 슬라이드 68–73)의 설치·연결은 [`../part13_agents_cli/coding_with_ai/`](../part13_agents_cli/coding_with_ai/README-KR.md)에 있다.

---

## 1. 폴더 구조

```text
part05_skills/
├── skills_agent/                    # SkillToolset 에이전트 (root_agent = skill_user_agent)
│   ├── agent.py                     # 파일 스킬 + 코드 스킬 + additional_tools + code_executor
│   └── skills/weather-report/
│       ├── SKILL.md                 # frontmatter(name · description · metadata.adk_additional_tools) + 지시문
│       ├── scripts/outdoor_rule.py  # L3: 결정론적 코드 (run_skill_script)
│       ├── references/rules.md      # L3: 예외 규칙 (load_skill_resource)
│       └── assets/briefing_template.md
├── skills_explorer.py               # 🟢 google.adk.skills 오프라인 탐색 (LLM 없음)
├── run_skills.py                    # 🔑 스킬 에이전트 실행 러너
└── README-KR.md
```

## 2. 슬라이드와 코드

| 슬라이드 | 내용 | 코드 |
|---|---|---|
| 58–59 | 에이전트 스킬, SKILL.md 폴더 · L1→L2→L3 | `skills_agent/skills/weather-report/` |
| 62 | 코딩 도구의 Skills vs ADK Skills | 이 폴더 = ADK Skills, 코딩 도구 스킬은 `part13_agents_cli/coding_with_ai/` |
| 63 | ADK Skills 구조: SkillToolset 연결 | `skills_agent/agent.py` |
| 64–65 | google.adk.skills 모듈 · `load_skill_from_dir()` 처리 흐름 · 검증 | `skills_explorer.py load` · `validate` |
| 66–67 | 런타임 구조 · 실행 중 동작(활성화 기록, 도구 동적 노출) | `skills_explorer.py toolset` · `run_skills.py` |
| 72 | 코딩 에이전트에 ADK 스킬 설치 | `skills_explorer.py coding` (설치 확인) |

## 3. 실행 (part05_skills 폴더에서)

```bash
cd part05_skills

# 🟢 LLM 없이: 로드 · 검증 · 도구 노출 · 코딩 에이전트 스킬
uv run skills_explorer.py                 # all
uv run skills_explorer.py validate        # load | validate | toolset | coding

# 🔑 Gemini 키 필요: 발견 → 활성화 → 실행
uv run run_skills.py                      # weather | greeting | all
adk run skills_agent               # 터미널 대화
adk web --port 8000                # 개발 UI (Events 탭에서 load_skill · get_weather 호출 확인)
```

## 4. 각 스크립트가 보여 주는 것

### 4.1 `uv run skills_explorer.py` — LLM 없이 스킬 동작 원리 보기 (🟢 키 불필요)

`google.adk.skills`를 직접 호출해, 설치된 `google-adk` 버전을 찍은 뒤 네 섹션을 출력한다 (인자로 `load | validate | toolset | coding` 중 하나만 고를 수 있다).

| 섹션 | 출력 내용 | 확인할 점 |
|---|---|---|
| `load` | **L1** `list_skills_in_dir`: 스킬별 `name`, description 길이, `metadata` (frontmatter만).<br>**L2 + L3** `load_skill_from_dir`: 지시문 길이와 `references/` · `assets/` · `scripts/` 파일 목록, `rules.md` 앞부분.<br>모델에 보여 주는 `<available_skills>` XML(이 버전에 있으면), 최신 API 이름(`load_skills_from_dir` 등)의 있음/없음. | 점진적 공개: L1은 작고 항상 노출, L2/L3는 필요할 때만 읽힌다. |
| `validate` | 임시 폴더에 만든 테스트 스킬 다섯 개를 로드해 ✔(성공) 또는 ✘(예외 종류 + 메시지)로 표시: 정상 · 폴더 이름 ≠ name · 대문자/밑줄 · SKILL.md 없음 · description 1,024자 초과. | 잘못된 스킬은 에이전트 시작 전, **로드 시점**에 실패한다. |
| `toolset` | `SkillToolset`이 모델에 주는 도구를 **활성화 전**(`list_skills`, `load_skill`, `load_skill_resource`, `run_skill_script`)과 State에 `weather-report` 활성화를 기록한 **활성화 후**(`… + get_weather`)로 비교. `search_skills` / `unload_skill` / `discovery_mode` / `lifecycle_config`가 이 버전에 있는지도 표시. | `get_weather`는 SKILL.md의 `metadata.adk_additional_tools`에 적혀 있어서 활성화 뒤에만 나타난다. |
| `coding` | 코딩 에이전트 스킬 폴더(`~/.agents/skills`, `~/.claude/skills`, Antigravity App·IDE / CLI)마다 경로와 스킬 개수, 그중 `google-agents-cli-*` 개수. 폴더가 없으면 `(not found)`. | 코딩 에이전트용 스킬도 같은 SKILL.md 형식이라 ADK 로더로 읽힌다. |

예시 (`toolset`):

```text
  Before activation: ['list_skills', 'load_skill', 'load_skill_resource', 'run_skill_script']
  State['_adk_activated_skill_skill_user_agent'] = ['weather-report']
  After activation : ['list_skills', 'load_skill', 'load_skill_resource', 'run_skill_script', 'get_weather']
```

### 4.2 `uv run run_skills.py` — 에이전트가 실제로 스킬을 쓰는 과정 (🔑 Gemini 키 필요)

데모(`weather | greeting | all`)마다 `skill_user_agent`에 메시지 하나를 보내고, 스트리밍되는 이벤트를 차례로 출력한다:

- `[user] …`: 보낸 메시지
- `tool call: <이름> {인자}`: 모델이 호출한 도구
- `tool resp: <이름> -> …`: 도구 결과 (앞 160자)
- `state_delta: {…}`: State 변경 (예: `load_skill`이 남기는 활성화 기록)
- `final: …`: 에이전트의 최종 답변

| 데모 | 보내는 메시지 | 예상 흐름 |
|---|---|---|
| `weather` | "Write a weather briefing for Seoul, Jeju, Daegu, and Gwangju. Are outdoor activities possible?" | `load_skill(weather-report)` → 도시별 `get_weather` → `run_skill_script(outdoor_rule.py)` → `load_skill_resource(rules.md, briefing_template.md)` → 도시마다 `[Weather Briefing]` 블록. 광주(Gwangju)는 데이터에 없어 "No information", 대구(Daegu, 35°C)는 "Not allowed"이며 실내 수업 안내 문구가 붙는다. |
| `greeting` | "Please give a welcome greeting to student Minsu Kim" | `load_skill(greeting-skill)` → `load_skill_resource(references/hello.txt)` → 학생 이름을 넣은 환영 인사. |

도구 호출 순서와 횟수는 모델이 정하므로 실행마다 달라질 수 있다. 판정 결과는 `outdoor_rule.py`가 내므로 항상 같다.

## 5. google-adk 2.6.3 (실습 환경) 기준 주의

- 모델이 받는 도구: `list_skills` · `load_skill` · `load_skill_resource` · `run_skill_script` (+ `registry=` 를 주면 `search_skills`).
  최신 2.14에는 `unload_skill`, `SkillToolset(discovery_mode=…, lifecycle_config=…)`가 추가됐다.
- `additional_tools`로 넘긴 도구(`get_weather`)는 SKILL.md의 `metadata.adk_additional_tools`에 이름이 있어야, 스킬이 활성화된 뒤에만 노출된다. 빠뜨리면 모델이 날씨를 지어낸다.
- `run_skill_script`는 `code_executor`가 있어야 동작한다. 실습은 `UnsafeLocalCodeExecutor`(현재 프로세스), 운영은 샌드박스 실행기를 쓴다.
- 스킬 규칙: name은 소문자 kebab-case 64자 이하, **폴더 이름 = name**, description 1,024자 이하 (`skills_explorer.py validate`로 확인).

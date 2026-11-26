# part04_llm_agent — LLM Agent 심화 기능

> 강의노트 **Part 4 · 04. LLM Agent 프로그래밍** (슬라이드 49–56)과 짝을 이룬다.

Google ADK의 `Agent` 핵심 구성 요소인 **도구 연동**, **프롬프트 템플릿(State 치환)**, **구조화 출력(`output_schema`)**, **모델 사고 설정(`Planner`)**, **타 공급자 모델 연동(`LiteLLM`)**을 다룹니다.

---

## 1. 폴더 구조 및 에이전트 목록

```text
part04_llm_agent/
├── weather_agent/     # 도구 호출 및 세션 State 연동
├── tutor_agent/       # 프롬프트 템플릿 내 세션 변수 치환 ({user:name}, {course})
├── reviewer_agent/    # Pydantic 기반 구조화 출력 강제 및 state['review'] 저장
├── planner_agent/     # BuiltInPlanner(사고 과정 노출) 및 PlanReActPlanner
├── litellm_agent/     # LiteLLM을 통한 타 모델 공급자(Anthropic Claude 등) 연동
├── run_with_runner.py # 🔑 통합 실행 러너 스크립트
├── tutor_state.json   # adk run / adk web 으로 tutor_agent 실행 시 넣을 초기 State
└── README-KR.md       # 현재 문서
```

---

## 2. 에이전트별 핵심 개념

| 에이전트 | 핵심 ADK 기능 | 특징 |
|---|---|---|
| **weather_agent** | 일반 함수 도구 연동 | 함수 시그니처와 독스트링 기반 자동 스키마 변환 |
| **tutor_agent** | State 템플릿 치환 | 지시문 내 `{user:name}` 형태로 세션 상태 변수 주입 |
| **reviewer_agent** | `output_schema`, `output_key` | Pydantic 모델로 응답 JSON 강제 및 `state['review']` 자동 저장 |
| **planner_agent** | `BuiltInPlanner`, `PlanReActPlanner` | Gemini Thinking 설정 (`include_thoughts=True`) |
| **litellm_agent** | `LiteLlm` 어댑터 | Gemini 외 Claude 등 이종 LLM 교체 실행 |

---

## 3. 실행 방법

### ① 통합 러너 실행 (🔑 Gemini 키 필요)
`part04_llm_agent` 폴더에서 `run_with_runner.py`를 실행합니다:

```bash
cd part04_llm_agent

# 전체 에이전트 순차 실행
uv run run_with_runner.py all

# 특정 에이전트만 개별 실행
uv run run_with_runner.py weather
uv run run_with_runner.py tutor
uv run run_with_runner.py reviewer
uv run run_with_runner.py planner
uv run run_with_runner.py litellm
```

### ② 대화형 인터페이스 (`adk web` / `adk run`)
```bash
# 원하는 에이전트 지정하여 REPL 실행
adk run weather_agent
adk run reviewer_agent

# 웹 UI에서 에이전트 선택 실행 (http://localhost:8000)
adk web --port 8000
```

> ⚠ 프로젝트 가상환경(`..\.venv\Scripts\Activate.ps1` 또는 `uv run ...`)에서 실행하세요. 에이전트 폴더는 스크립트가 아니라 패키지이므로 `python .\tutor_agent\`처럼 실행할 수 없습니다.

### ③ tutor_agent 실행하기 (초기 State 필요)

`tutor_agent`의 지시문에는 State 템플릿이 두 개 들어 있습니다.

| 템플릿 | 의미 | 값이 없으면 |
|---|---|---|
| `{course}` | 세션 State의 과목명 | **오류** — `Context variable not found: `course` in agent 'tutor'.` |
| `{user:name?}` | 학생 이름 (user 범위) | `?`가 붙어 있어 선택 항목 → 빈 문자열로 치환 |

그래서 `adk run tutor_agent`만 실행하면 LLM을 호출하기도 전에 오류가 납니다. 세션을 **초기 State와 함께** 만들어야 합니다. 예시 State는 [tutor_state.json](tutor_state.json)에 있습니다.

```json
{ "course": "Agentic AI", "user:name": "Kim Chulsoo" }
```

**(a) 통합 러너** — `create_session(state=...)`로 State를 주입합니다.
```bash
uv run run_with_runner.py tutor
```

**(b) `adk run --state` — bash / zsh** (`adk run`에는 `--state_file` 옵션이 없고, JSON 문자열을 받는 `--state`만 있습니다):
```bash
# 대화형 REPL
adk run --state '{"course": "Agentic AI", "user:name": "Kim Chulsoo"}' tutor_agent

# 질문 하나만 실행
adk run --state "$(cat tutor_state.json)" tutor_agent "What is a Runner?"
```

**(c) `adk run --state` — Windows PowerShell 5.1** — 외부 프로그램에 인자를 넘길 때 JSON 안의 큰따옴표가 지워지므로 `\"`로 이스케이프해야 합니다.
```powershell
# 인라인 JSON
adk run --state '{\"course\": \"Agentic AI\", \"user:name\": \"Kim Chulsoo\"}' tutor_agent

# tutor_state.json 파일 내용을 넘기기
adk run --state ((Get-Content tutor_state.json -Raw) -replace '"','\"') tutor_agent
```

**(d) `adk web`** — 화면의 "New Session" 버튼은 빈 State로 세션을 만들기 때문에, API로 세션을 먼저 만든 뒤 UI에서 선택합니다.
```powershell
adk web --port 8000      # 터미널 1

# 터미널 2 (PowerShell): 초기 State를 넣어 세션 s1 생성 (웹 UI의 기본 user_id는 "user")
Invoke-RestMethod -Method Post -ContentType "application/json" `
  -Uri http://localhost:8000/apps/tutor_agent/users/user/sessions `
  -Body (@{ session_id = "s1"; state = (Get-Content tutor_state.json -Raw | ConvertFrom-Json) } | ConvertTo-Json)
```
```bash
# 터미널 2 (bash/curl)
curl -X POST http://localhost:8000/apps/tutor_agent/users/user/sessions \
  -H "Content-Type: application/json" \
  -d '{"session_id": "s1", "state": {"course": "Agentic AI", "user:name": "Kim Chulsoo"}}'
```
브라우저에서 `tutor_agent` 선택 → Sessions 목록에서 `s1` 열기 → 대화를 시작합니다. State 탭에서 `course`와 `user:name`을 확인할 수 있습니다.

**실험해 볼 것**
- State에서 `user:name`을 빼기 → 튜터가 이름을 부르지 않습니다(`{user:name?}`가 빈 값이 됨).
- `course`를 빼기 → `Context variable not found` 오류가 납니다(필수 템플릿).
- `course`를 바꾸기(예: `"Data Structures"`) → 같은 질문에 해당 과목 관점으로 답합니다.

### ④ `adk run --state ... tutor_agent`의 내부 동작

```bash
adk run --state '{"course": "Agentic AI", "user:name": "Kim Chulsoo"}' tutor_agent
```

**1. CLI가 State를 읽음** — `--state`의 JSON 문자열을 파싱해 dict로 만듭니다.
```python
{"course": "Agentic AI", "user:name": "Kim Chulsoo"}
```

**2. 에이전트를 불러오고 세션을 만듦**
- `tutor_agent/agent.py`의 `root_agent`를 불러옵니다.
- `session_service.create_session(app_name="tutor_agent", user_id="user", state={...})`로 새 세션을 만듭니다.
- 세션 서비스는 키 앞의 접두어에 따라 저장 범위를 나눕니다.

| 키 | 범위 | 의미 |
|---|---|---|
| `course` | 세션 범위 | 이 세션에서만 쓰는 값 |
| `user:name` | 사용자 범위 | 같은 `user_id`의 다른 세션에서도 함께 쓰는 값 |

- 다시 읽을 때는 두 범위가 합쳐져서 `session.state`에서 두 키가 모두 보입니다.
- 기본값(`--use_local_storage`)에서는 `tutor_agent/.adk/` 아래 로컬 DB에 저장됩니다.

**3. 질문을 입력하면 instruction에 값을 채움** — LLM을 호출하기 전에 ADK의 instruction 처리 단계(`inject_session_state`)가 템플릿을 바꿉니다.

| 템플릿 | 찾는 키 | 결과 |
|---|---|---|
| `{course}` | `state["course"]` | `Agentic AI` |
| `{user:name?}` | `state["user:name"]` | `Kim Chulsoo` (`?`가 있어 선택 항목이므로, 값이 없으면 빈 문자열이 됨) |

**4. LLM이 실제로 받는 system instruction**
```text
You are the teaching assistant for the Agentic AI course.
Student name: Kim Chulsoo
1) First, restate the question in one sentence.
2) Answer in the order: concept → example → check question.
3) If you don't know, say you don't know.
If a student name is given, address the student by name politely.
```
그래서 답변은 "Kim Chulsoo님, ..."처럼 이름을 부르면서 시작하고, 질문 재진술 → 개념 → 예시 → 확인 질문 순서로 이어집니다.

**참고할 점**
- **값은 매 턴 새로 채워집니다.** 대화 중에 도구나 콜백이 State를 바꾸면 다음 턴 instruction에 바로 반영됩니다.
- **실행할 때마다 새 세션이 생깁니다.** 다만 `user:name`은 사용자 범위라서, 로컬 저장소를 쓰는 동안에는 같은 `user_id`의 다른 세션에서도 남아 있습니다.
- **PowerShell 5.1에서 따옴표가 지워지는 이유:** PowerShell 5.1은 외부 프로그램(`adk.exe`)에 인자를 넘길 때 문자열 안의 `"`를 이스케이프하지 않습니다. 그래서 `'{"course": "Agentic AI"}'`를 그대로 쓰면 프로그램은 `{course: Agentic` 같은 깨진 문자열을 받고 JSON 파싱에 실패합니다. (c)처럼 `\"`로 이스케이프하거나, 중지 구문 `--%`를 씁니다.
  ```powershell
  adk run --% --state "{\"course\": \"Agentic AI\", \"user:name\": \"Kim Chulsoo\"}" tutor_agent
  ```

---

## 4. Planner: `BuiltInPlanner` vs `PlanReActPlanner`

ADK의 Planner는 **계획 엔진이 아닙니다**. 매 LLM 호출 전에 *모델이 어떻게 생각하도록 요청할지*(`build_planning_instruction` / `apply_thinking_config`)와, 호출 후 *응답을 어떻게 후처리할지*(`process_planning_response`)를 바꾸는 작은 훅입니다. `Agent(planner=...)`로 붙입니다([planner_agent/agent.py](planner_agent/agent.py) 참고).

### 4-1. `BuiltInPlanner` — 모델 내장 thinking 기능 사용

```python
from google.adk.planners import BuiltInPlanner
from google.genai import types

thinking_agent = Agent(
    name="thinker",
    model="gemini-3.8-flash",
    instruction="Think step by step, then answer concisely with only the conclusion.",
    planner=BuiltInPlanner(
        thinking_config=types.ThinkingConfig(
            include_thoughts=True,   # 사고 요약을 thought=True 파트로 돌려받음
            thinking_level="low",    # minimal | low | medium | high
        )),
)
```

- **하는 일:** 모델 호출 전에 `thinking_config`를 `llm_request.config.thinking_config`에 넣습니다. `generate_content_config`에 이미 `thinking_config`가 있으면 Planner 값으로 덮어씁니다(경고 출력).
- **하지 않는 일:** 시스템 지시문을 추가하지 않고(`build_planning_instruction`이 `None` 반환), 응답도 건드리지 않습니다(`process_planning_response`가 `None` 반환). 추론은 **모델 내부에서** 일어납니다.
- **주요 설정:**
  - `thinking_level`(`minimal`/`low`/`medium`/`high`) 또는 `thinking_budget`(토큰 수) — **둘 중 하나만** 사용하며 동시에 쓰지 않습니다.
  - `include_thoughts=True` — 모델이 사고 요약을 `Part(thought=True)`로 돌려줍니다. 이벤트 스트림과 adk web UI에는 보이지만 최종 답변 텍스트에는 포함되지 않습니다.
- **요구 사항:** thinking을 지원하는 모델이어야 합니다(예: Gemini 2.5+ / 3.x). thinking 토큰은 과금되고 지연 시간도 늘어나므로, 작업에 필요할 때만 수준을 올립니다.

### 4-2. `PlanReActPlanner` — 프롬프트로 구현한 ReAct 방식 계획

```python
from google.adk.planners import PlanReActPlanner

react_agent = Agent(name="reactor", model=MODEL,
                    instruction="Make a plan, then answer.",
                    planner=PlanReActPlanner())
```

- **하는 일:** 모델에게 (1) 계획을 세우고, (2) 도구 호출과 추론을 번갈아 수행하고, (3) 하나의 최종 답을 내라는 긴 시스템 지시문을 덧붙이며, 다음 태그를 사용하게 합니다.
  `/*PLANNING*/` → `/*ACTION*/` · `/*REASONING*/` → (계획이 실패하면 `/*REPLANNING*/`) → `/*FINAL_ANSWER*/`
- **응답 후처리:** `/*FINAL_ANSWER*/` 앞의 텍스트와 계획 태그로 시작하는 텍스트는 태그를 제거한 뒤 `thought=True`로 표시합니다. `/*FINAL_ANSWER*/` 뒤의 텍스트만 보이는 답변으로 남습니다. 응답에 함수 호출이 있으면 첫 번째 호출 묶음까지만 남기고 그 뒤의 텍스트는 버립니다.
- **요구 사항:** 없음. 순수 프롬프팅이므로 **내장 thinking이 없는 모델**(예: LiteLLM을 통한 타 공급자 모델)에서도 동작합니다. 대신 모델이 태그 형식을 잘 따르는지에 의존합니다.

### 4-3. 비교

| | `BuiltInPlanner` | `PlanReActPlanner` (ReAct 기반) |
|---|---|---|
| 동작 방식 | 모델 API 기능 (`ThinkingConfig`) | 프롬프트 엔지니어링 (시스템 지시문 + 태그) |
| 추론이 일어나는 곳 | 모델 내부 (숨겨진 thinking 토큰) | 출력 텍스트 안, 태그로 구분된 구간 |
| 프롬프트 변경 | 없음 | 긴 계획 지시문 추가 |
| 응답 후처리 | 없음 (모델이 직접 thought 표시) | 태그 분리, 추론을 `thought=True`로 표시, `FINAL_ANSWER` 부분만 유지 |
| 모델 요구 사항 | thinking 지원 모델 (Gemini 2.5+/3.x) | 지시를 잘 따르는 모든 모델 |
| 조절 항목 | `thinking_level` 또는 `thinking_budget`, `include_thoughts` | 없음 (고정 프롬프트) |
| 계획 노출 | 사고 요약만 (`include_thoughts=True`일 때) | 계획·추론·재계획 텍스트 전체 |
| 비용 | thinking 토큰 (출력 토큰으로 과금) | 더 긴 프롬프트 + 더 긴 출력 텍스트 |
| 안정성 | 높음: 깨질 형식이 없음 | 모델의 태그 형식 준수 여부에 좌우됨 |
| 사용 시점 | Gemini 사용 시 기본 선택 | 내장 thinking이 없는 모델, 또는 계획 → 실행 → 재계획 과정을 명시적으로 보여 주고 싶을 때(교육·디버깅) |

**정리:** Gemini에서는 `BuiltInPlanner`를 쓰고 `thinking_level`로 조절합니다. 모델에 내장 thinking이 없거나, 계획과 ReAct 루프를 글로 명시적으로 남기고 싶을 때 `PlanReActPlanner`를 씁니다. 어느 쪽이든 도구 호출 루프는 ADK가 직접 돌리며, Planner는 그 루프 안에서 모델이 추론하는 방식만 바꿉니다.

`uv run run_with_runner.py planner`로 두 방식을 비교해 볼 수 있습니다(17 × 23 → `thinker`, 주말 여행 계획 → `reactor`). `adk web`에서는 [planner_agent/agent.py](planner_agent/agent.py) 맨 아래의 `root_agent = ...`로 노출할 에이전트를 바꿉니다.




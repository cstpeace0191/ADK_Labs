# part06_tools — ADK Tools (도구 확장과 통합)

> 강의노트 **Part 6 · 06. Tools: 에이전트의 손과 발** (슬라이드 75–82)과 짝을 이룬다. Skills(SkillToolset)는 Part 5 → [`../part05_skills/`](../part05_skills/README-KR.md)

Google ADK에서 에이전트가 외부 세계와 상호작용하는 5가지 도구 패턴(**Function Tool + Context/Confirmation**, **AgentTool**, **MCP**, **OpenAPI**, **Long Running Tool**)을 다룹니다.

---

## 1. 폴더 구조 및 서브 에이전트

```text
part06_tools/
├── shop_agent/          # ToolContext(장바구니 State 조작) + 결제 전 사용자 확인(require_confirmation)
├── analyst_agent/       # AgentTool: 다른 에이전트(코드 실행기, 웹 검색기)를 도구로 등록
├── mcp_agent/           # McpToolset: Model Context Protocol 파일시스템 서버 연동 (Node.js 필요)
├── openapi_agent/       # OpenApiToolset: hr_api.yaml 기반 REST API 자동 도구화 (+ 목업 서버)
├── refund_agent/        # LongRunningFunctionTool: 비동기 결재/승인 대기 도구 패턴
├── data/reports/        # mcp_agent 실습용 샘플 텍스트/마크다운 파일
├── run_tools.py         # 🔑 part06 통합 실습 러너 (shop · analyst · mcp · openapi · refund)
└── README-KR.md            # 현재 문서
```

---

## 2. 도구별 핵심 개념 및 특징

| 서브폴더 | 핵심 도구 클래스 | 주요 메커니즘 |
|---|---|---|
| **shop_agent** | `FunctionTool` | `ToolContext`를 통해 세션 `state['cart']` 변경, `require_confirmation=True`로 결제 전 이벤트 발행 |
| **analyst_agent** | `AgentTool` | 서브 에이전트(`searcher`, `calculator`)를 함수처럼 호출하여 계산 및 검색 위임 |
| **mcp_agent** | `McpToolset` | 앤스로픽 표준 MCP 서버(`@modelcontextprotocol/server-filesystem`)와 Stdio 통신 |
| **openapi_agent** | `OpenApiToolset` | OpenAPI 3.0 사양서(`hr_api.yaml`)를 읽어 REST API 엔드포인트를 함수 도구로 자동 변환 |
| **refund_agent** | `LongRunningFunctionTool` | 실행 즉시 결과를 내지 않고 `invocation_id`를 반환한 뒤 나중에 승인 결과 주입 |

---

## 3. 프로젝트별 테스트 내용

각 프로젝트가 **무엇을 검증하는지**, 그리고 `run_tools.py`가 **어떤 시나리오로 확인하는지** 정리합니다.

### 🛒 shop_agent — Function Tool · ToolContext · 실행 전 사용자 확인 (슬라이드 77, 82)
- **테스트 목적**
  1. **일반 Python 함수 = 도구**: 타입 힌트와 docstring만으로 도구 스키마가 자동 생성되는지 (`list_products`, `add_to_cart`, `view_cart`)
  2. **ToolContext로 세션 State 조작**: `tool_context.state["cart"]`에 쓴 값이 `state_delta` 이벤트로 기록되고, 다음 턴에도 장바구니가 유지되는지
  3. **에러를 예외 대신 값으로 반환**: 수량 0 이하·없는 상품 ID에 `{"status": "error", "error_message": ...}`를 돌려주는 방식
  4. **되돌리기 어려운 동작의 사람 확인**: `FunctionTool(checkout, require_confirmation=True)`로 결제 직전에 `adk_request_confirmation` 호출이 발생하고, 승인(`{"confirmed": True}`)을 받아야 실제 결제가 실행되는지
- **러너 시나리오** (`uv run run_tools.py shop`)
  1. "키보드 1개, 마우스 2개 담아줘" → `list_products`로 ID 조회 후 `add_to_cart` 2회, `state_delta` 출력
  2. "장바구니 보여줘" → `view_cart`로 합계 계산 (89,000 + 25,000×2 = 139,000원)
  3. "결제해줘" → `adk_request_confirmation` (pending) → 러너가 승인 응답 주입 → `checkout` 실행, 주문번호 `ORD-0001` 반환

### 📊 analyst_agent — AgentTool (슬라이드 79)
- **테스트 목적**
  1. **Gemini 전용 내장 도구의 제약 우회**: `google_search`와 `BuiltInCodeExecutor`는 한 에이전트에서 다른 도구와 섞기 어려우므로, 각각 전용 에이전트(`searcher`, `calculator`)로 분리한 뒤 `AgentTool`로 감싸 부모가 함수처럼 호출하는 패턴
  2. **이종 도구 혼합**: AgentTool 2개와 일반 함수 도구(`shop_agent`에서 import한 `list_products`, `add_to_cart`)를 한 에이전트에 함께 등록할 수 있는지
- **러너 시나리오** (`uv run run_tools.py analyst`)
  1. "Google ADK 최신 Python 버전 검색" → `searcher` 호출 (웹 검색 + 출처 요약)
  2. "1부터 100까지 소수의 합" → `calculator` 호출 (코드를 작성·실행하여 정확한 값 1060 산출)

### 📁 mcp_agent — McpToolset (슬라이드 80)
- **테스트 목적**
  1. **표준 프로토콜로 외부 도구 연결**: `npx @modelcontextprotocol/server-filesystem` 서버를 Stdio로 띄우고, 서버가 노출한 도구를 ADK 도구로 자동 등록하는지
  2. **최소 권한 원칙**: `tool_filter=["read_text_file", "read_file", "list_directory"]`로 읽기 도구만 노출하고 쓰기·삭제 도구는 차단
  3. **접근 범위 제한**: 서버 인자로 `data/reports/` 폴더만 허용
  4. **자원 정리**: 실행 후 `fs_tools.close()`로 MCP 서버 프로세스를 종료
- **러너 시나리오** (`uv run run_tools.py mcp`)
  - "reports 폴더에 어떤 파일이 있고, Q3 매출 이슈는?" → `list_directory` → `read_text_file(q3_sales.md)` → 내용 요약

### 🏢 openapi_agent — OpenAPIToolset + 인증 헤더 (슬라이드 81)
- **테스트 목적**
  1. **사양서 → 도구 자동 변환**: `hr_api.yaml`의 `operationId`(`get_leave_balance`, `list_holidays`)가 그대로 도구 이름이 되는지
  2. **인증 정보 분리**: API 키를 코드에 하드코딩하지 않고 환경변수 `HR_API_KEY`(운영 시 Secret Manager)에서 읽어 `header_provider`로 `X-API-Key` 헤더에 첨부
  3. **실제 HTTP 호출**: 목업 서버(`hr_mock_server.py`, FastAPI, 포트 8077)가 키를 검증(불일치 시 401, 없는 사번은 404)
- **러너 시나리오** (`uv run run_tools.py openapi`, 목업 서버 선기동 필요)
  1. "직원 E1001 연차 며칠 남았어?" → `get_leave_balance` → 11.5일
  2. "올해 남은 회사 휴일은?" → `list_holidays` → 12/25 크리스마스, 12/31 창립기념일

### 💸 refund_agent — LongRunningFunctionTool (슬라이드 82)
- **테스트 목적**
  1. **비동기 승인 대기**: 도구가 즉시 `{"status": "pending", "ticket": ...}`를 반환하고, 해당 호출 ID가 이벤트의 `long_running_tool_ids`에 기록되는지
  2. **나중에 결과 주입**: 외부 시스템(관리자)의 승인 결과를 **같은 function_call id**의 `FunctionResponse`로 보내면, 에이전트가 대화를 이어 최종 결과를 사용자에게 알리는지
- **러너 시나리오** (`uv run run_tools.py refund`)
  1. "주문 ORD-1001 35000원 환불해줘" → `request_refund` (pending), `TICKET-0001` 발급 → "승인 대기 중" 안내
  2. 러너가 관리자 승인 `{"status": "approved", "approver": "manager_kim"}`을 주입 → 에이전트가 환불 승인 결과 안내

### 요약: shop의 확인 vs refund의 장기 실행

| 구분 | shop_agent (`require_confirmation`) | refund_agent (`LongRunningFunctionTool`) |
|---|---|---|
| 도구 실행 시점 | 사용자 승인 **후** 실행 | **즉시** 실행 (pending 반환) |
| 대기 대상 | 사용자 확인 (`adk_request_confirmation`) | 외부 시스템/관리자의 처리 결과 |
| 재개 방법 | `{"confirmed": True}` 응답 | 원래 function_call id로 최종 결과 응답 |

---

## 4. 실행 방법

모든 명령은 `part06_tools` 폴더에서 실행합니다.

### ① 통합 러너 실행 (🔑 Gemini 키 필요)
```bash
cd part06_tools

# 전체 도구 순차 실행
uv run run_tools.py all

# 특정 도구만 선택 실행
uv run run_tools.py shop
uv run run_tools.py analyst
uv run run_tools.py refund
```

### ② 외부 서버가 필요한 도구 실행

#### 1) OpenAPI 도구 (`openapi_agent`)
목업 HR 서버를 먼저 띄운 후 실행합니다:
```bash
# 터미널 1: 목업 서버 기동 (포트 8077)
uv run openapi_agent/hr_mock_server.py

# 터미널 2: 에이전트 실행
uv run run_tools.py openapi
```

#### 2) MCP 파일시스템 도구 (`mcp_agent`)
Node.js(`npx`)가 설치되어 있어야 합니다:
```bash
uv run run_tools.py mcp
```
> ⚠ **MCP 버전 주의**: ADK 2.6은 `mcp 1.x`와 호환됩니다. 문제 발생 시 `uv pip install "mcp>=1.24,<2"`를 실행합니다.

### ③ 대화형 인터페이스 (`adk web` / `adk run`)
```bash
# 쇼핑 에이전트 대화 실행
adk run shop_agent

# 웹 개발 UI 실행 (http://localhost:8000)
adk web --port 8000
```




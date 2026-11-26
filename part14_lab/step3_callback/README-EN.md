# step3_callback — Step 3: Personal Data Protection Guardrail Agent

A guardrail step that proactively detects and blocks sensitive information, such as resident registration numbers or passwords, that students enter in the chat window before the LLM is called.

---

## 1. How It Works

- **Entry point**: `root_agent` in `agent.py`
- **Guardrail logic (`guardrails.py`)**:
  - `before_model_callback`: if the resident registration number regex pattern (`\d{6}-\d{7}`) matches, it immediately returns an `LlmResponse` saying `"개인정보(주민등록번호)는 입력하지 마세요."` ("Do not enter personal information (resident registration number).") and cancels the LLM API request.

---

## 2. How to Run

Run from the `part14_lab` folder:

```bash
cd part14_lab
uv run run_lab.py 3
```

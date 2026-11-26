# feedback_workflow — Interactive Feedback Incorporation Workflow

A HITL pattern that presents the user with multiple candidates (recommended travel itineraries, etc.) and a metadata payload, then readjusts the final result to reflect the items the user selected and their free-form comments.

---

## 1. How It Works

- **Entry point**: `root_agent` in `agent.py`
- **Execution flow**:
  1. When a city (e.g., "서울" / Seoul) is entered, four recommended activities are generated
  2. Waits for user feedback along with `payload={'city': '서울', 'activities': [...]}`
  3. The user sends `{'liked': ['고궁 산책', '한강 자전거'], 'comment': '오전 위주로'}` (liked: "palace walk", "Han River cycling"; comment: "mostly in the morning")
  4. The next node accepts the user's feedback and outputs the finalized personalized itinerary

---

## 2. How to Run

🟢 **Runs without an LLM key.**

```bash
cd part10_dynamic_hitl
uv run run_part10.py
```

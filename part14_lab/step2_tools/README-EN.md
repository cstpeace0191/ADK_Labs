# step2_tools — Step 2: Agent with Academic DB Tools

The step in which Python function tools for looking up an individual student's grades and course enrollment are integrated into the agent.

---

## 1. How It Works

- **Entry point**: `root_agent` in `agent.py`
- **Added tools**:
  - `get_grades(student_id)`: looks up a specific student's grades per course (A+, B0, etc.)
  - `get_courses(student_id)`: looks up the list of courses enrolled in this semester

---

## 2. How to Run

Run from the `part14_lab` folder (🔑 Gemini key required):

```bash
cd part14_lab
uv run run_lab.py 2
```

# part14_lab — Capstone Lab: Step-by-Step Development of an Academic Inquiry AI Agent

> Pairs with the lecture notes **Part 14 · 14. Lab and Wrap-Up** (slide 158, "Lab: Growing an Academic Inquiry Agent Step by Step").

A progressive 7-step development project that brings together every ADK feature covered in the course (basic LLM → tool integration → guardrails → workflows → HITL/retry → evaluation → observability) into a single academic inquiry system.

---

## 1. Folder Layout by Step

```text
part14_lab/
├── step1_basic/         # Step 1: basic academic guidance LLM agent
├── step2_tools/         # Step 2: tools for querying the student academic database (grades/enrollment)
├── step3_callback/      # Step 3: guardrail callback that blocks personal data input (resident registration numbers, etc.)
├── step4_workflow/      # Step 4: graph workflow that routes automatically by query type (🟢 offline)
├── step5_hitl_retry/    # Step 5: HITL approval gate for grade correction requests and retry on transient failures (🟢 offline)
├── step6_eval_deploy/   # Step 6: adk eval quality evaluation based on academic.evalset.json
├── step7_observability/ # Step 7: observing the step 4 · 5 workflows with OpenTelemetry (🟢 offline)
├── run_lab.py           # Unified runner script for each step
└── README-EN.md            # This document
```

---

## 2. Learning Goals by Step

| Step | Main implementation | Run command (part14_lab folder) |
|---|---|---|
| **Step 1** | Basic agent instructions and model configuration | `uv run run_lab.py 1` (🔑) |
| **Step 2** | Integrating the `get_grades` and `get_courses` Python tools | `uv run run_lab.py 2` (🔑) |
| **Step 3** | Blocking resident registration number PII leaks with `before_model_callback` | `uv run run_lab.py 3` (🔑) |
| **Step 4** | Branching graph for academic regulations / grades / enrollment queries | `uv run run_lab.py 4` (🟢) |
| **Step 5** | HITL gate for professor/staff approval on grade correction requests | `uv run run_lab.py 5` (🟢) |
| **Step 6** | `academic.evalset.json` benchmark evaluation | `adk eval step3_callback step6_eval_deploy/academic.evalset.json ...` |
| **Step 7** | Observability: per-request traces · per-node latency · routes · personal data audit · OpenMetrics (slide 159) | `uv run run_lab.py 7` (🟢) |

---

## 3. How to Run

Run from the `part14_lab` folder:

```bash
cd part14_lab

# Run steps 1–5 and step 7 sequentially
uv run run_lab.py all

# Run only a specific step
uv run run_lab.py 1
uv run run_lab.py 4   # 🟢 can run offline
uv run run_lab.py 5   # 🟢 can run offline

# Step 7: observe steps 4 · 5 with OpenTelemetry (🟢 offline)
uv run run_lab.py 7

# Step 6: run the adk eval quality benchmark (evaluates 3 cases)
adk eval step3_callback step6_eval_deploy/academic.evalset.json --config_file_path step6_eval_deploy/test_config.json

# Run the web dev UI
adk web --port 8000
```

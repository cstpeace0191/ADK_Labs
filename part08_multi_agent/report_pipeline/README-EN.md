# report_pipeline — Report Writing System Based on Pipeline Containers

A lab that builds a multi-stage report writing pipeline using ADK 1.x workflow container agents (`SequentialAgent`, `ParallelAgent`, `LoopAgent`).

---

## 1. How It Works

- **Entry point**: `root_agent` in `agent.py`
- **Pipeline flow**:
  1. **`ParallelAgent` (research)**: a technology trend analyst and a market research analyst collect information in parallel
  2. **`drafter` (drafting)**: combines the collected material to produce the first report draft
  3. **`LoopAgent` (quality review loop)**:
     - The reviewer (`reviewer`) evaluates the draft and repeats revision feedback until it reaches the acceptance criterion (Pass)

---

## 2. How to Run

Run from the `part08_multi_agent` folder:

```bash
cd part08_multi_agent
uv run run_multi_agent.py pipeline
```

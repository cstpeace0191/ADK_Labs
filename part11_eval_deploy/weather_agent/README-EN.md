# weather_agent — Weather Agent Under Evaluation and Benchmark Dataset

Contains the agent evaluated by `adk eval` and `AgentEvaluator`, the golden dataset (`weather.evalset.json`), and the evaluation config (`test_config.json`).

---

## 1. Files

- `agent.py`: definition of an agent with a weather lookup tool (`get_weather`)
- `weather.evalset.json`:
  - A collection of evaluation cases (e.g., "Weather in Seoul?", "Weather in Jeju?")
  - Expected tool calls (`expected_tool_calls`) and expected responses (`expected_responses`) for each case
- `test_config.json`:
  - Evaluation metric configuration (`tool_trajectory_evaluator`, `response_evaluator`)
  - Thresholds and weights

---

## 2. How to Run the Evaluation

Run from the parent `part11_eval_deploy` folder:

```bash
cd part11_eval_deploy
adk eval weather_agent weather_agent/weather.evalset.json --config_file_path weather_agent/test_config.json --print_detailed_results
```

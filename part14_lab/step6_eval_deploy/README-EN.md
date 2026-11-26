# step6_eval_deploy — Step 6: Academic Agent Quality Evaluation Benchmark

A collection of evaluation resources that verify the response quality and tool-call accuracy of the developed academic agent against a golden dataset (`academic.evalset.json`).

---

## 1. Files

- `academic.evalset.json`:
  - Three representative academic inquiry questions (grade lookup, enrolled course lookup, a personal data leak prevention query) and the expected output for each
- `test_config.json`:
  - Evaluation metric configuration for measuring the ROUGE-1 score and tool trajectory match
- `make_evalset.py`:
  - A utility that automatically extracts/generates an evaluation dataset from conversation session logs

---

## 2. How to Run the Evaluation

Run from the parent `part14_lab` folder:

```bash
cd part14_lab
adk eval step3_callback step6_eval_deploy/academic.evalset.json --config_file_path step6_eval_deploy/test_config.json
```

### Expected output example
```text
Evaluation Results:
  Total test cases: 3
  Tests passed: 3
  Tests failed: 0
```

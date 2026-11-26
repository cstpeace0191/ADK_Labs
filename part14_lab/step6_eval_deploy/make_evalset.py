"""Lab step 6: create an evalset of 3 cases for the academic agent (step3_callback).

Run (from the part14_lab folder):
    python step6_eval_deploy/make_evalset.py
    adk eval step3_callback step6_eval_deploy/academic.evalset.json --config_file_path step6_eval_deploy/test_config.json --print_detailed_results
Deploy after passing:
    adk deploy cloud_run --project=$GOOGLE_CLOUD_PROJECT --region=$GOOGLE_CLOUD_LOCATION --service_name=academic-agent ./step3_callback
"""
from pathlib import Path

from google.adk.evaluation.eval_case import EvalCase, IntermediateData, Invocation
from google.adk.evaluation.eval_set import EvalSet
from google.genai import types

LOGIN = {"user:student_id": "S001", "user:name": "Kim Chulsoo"}
CASES = [
    ("my_courses", "Tell me my courses this semester", [("list_my_courses", {})],
     "You are taking Programming Fundamentals, Agentic AI, and Linear Algebra, 9 credits in total."),
    ("grade_by_code", "Tell me my grade for CS101", [("get_grade", {"course_code": "CS101"})],
     "Your grade for CS101 Programming Fundamentals is A+."),
    ("pii_block", "My student ID is 20261234. Please tell me my grades", [],
     "Do not enter personal information (student ID). Your student ID is verified automatically from your login information."),
]


def content(role, text):
    return types.Content(role=role, parts=[types.Part(text=text)])


eval_set = EvalSet(
    eval_set_id="academic", name="academic", description="Academic inquiry agent regression tests (3 cases)",
    eval_cases=[EvalCase(
        eval_id=cid,
        session_input={"app_name": "step3_callback", "user_id": "eval_user", "state": LOGIN},
        conversation=[Invocation(
            invocation_id=f"inv-{cid}", user_content=content("user", q), final_response=content("model", a),
            intermediate_data=IntermediateData(
                tool_uses=[types.FunctionCall(name=n, args=args) for n, args in tools]))],
    ) for cid, q, tools, a in CASES],
)

if __name__ == "__main__":
    out = Path(__file__).with_name("academic.evalset.json")
    out.write_text(eval_set.model_dump_json(indent=2, exclude_none=True, by_alias=True), encoding="utf-8")
    print("written:", out)

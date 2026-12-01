from app.models import GenerateRequest, ProblemExplanation


def test_generate_request_validation():
    assert GenerateRequest(problem_number=11).problem_number == 11


def test_explanation_schema():
    payload = {
        "title": "Demo", "statement": "Statement",
        "recommended_approach": "optimal",
        "approaches": [{
            "name": "Brute force", "intuition": "Try all candidates",
            "algorithm": ["Loop"], "code": "pass",
            "time_complexity": "O(n^2)", "space_complexity": "O(1)",
            "correctness": "Every candidate is checked"
        }]
    }
    assert ProblemExplanation.model_validate(payload).title == "Demo"

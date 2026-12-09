import pytest
from pydantic import ValidationError

from app.models import ProblemExplanation


def test_minimal_explanation_schema():
    item = ProblemExplanation(
        title="Two Sum", statement="Find two indices.", recommended_approach="Hash map",
        approaches=[{
            "name": "Hash map", "intuition": "Find complement.", "code": "pass",
            "time_complexity": "O(n)", "space_complexity": "O(n)", "correctness": "Invariant.",
        }],
    )
    assert item.approaches[0].code == "pass"


def test_approach_requires_code():
    with pytest.raises(ValidationError):
        ProblemExplanation.model_validate({
            "title": "x", "statement": "y", "recommended_approach": "z",
            "approaches": [{
                "name": "a", "intuition": "b", "time_complexity": "O(1)",
                "space_complexity": "O(1)", "correctness": "c",
            }],
        })

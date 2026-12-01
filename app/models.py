from typing import Literal
from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    problem_number: int = Field(ge=1, le=4000)
    language: Literal["python", "java", "cpp", "javascript"] = "python"
    render_video: bool = False


class Approach(BaseModel):
    name: str
    intuition: str
    algorithm: list[str] = Field(default_factory=list)
    code: str
    time_complexity: str
    space_complexity: str
    correctness: str


class TestCase(BaseModel):
    label: str
    input: str
    expected_output: str | None = None
    explanation: str


class ProblemExplanation(BaseModel):
    title: str
    difficulty: str = "Unknown"
    statement: str
    examples: list[TestCase] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    approaches: list[Approach] = Field(default_factory=list)
    edge_cases: list[TestCase] = Field(default_factory=list)
    recommended_approach: str
    narration: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class JobStatus(BaseModel):
    job_id: str
    status: Literal["queued", "running", "completed", "failed"]
    message: str
    result: ProblemExplanation | None = None
    video_url: str | None = None
    error: str | None = None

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
    code_walkthrough: list[str] = Field(default_factory=list)
    time_complexity_reasoning: str = ""
    space_complexity_reasoning: str = ""


class DryRunStep(BaseModel):
    step: int
    state: str
    action: str


class TestCase(BaseModel):
    label: str
    input: str
    expected_output: str | None = None
    explanation: str
    steps: list[DryRunStep] = Field(default_factory=list)


class SceneBeat(BaseModel):
    narration: str
    visual: str
    focus: str = ""
    code_lines: list[int] = Field(default_factory=list)
    duration_hint: float | None = None


class ProblemExplanation(BaseModel):
    title: str
    difficulty: str = "Unknown"
    statement: str
    input_output_contract: str = ""
    constraints: list[str] = Field(default_factory=list)
    examples: list[TestCase] = Field(default_factory=list)
    approaches: list[Approach] = Field(default_factory=list)
    edge_cases: list[TestCase] = Field(default_factory=list)
    recommended_approach: str
    recommendation_reason: str = ""
    narration: list[str] = Field(default_factory=list)
    animation_beats: list[SceneBeat] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class JobStatus(BaseModel):
    job_id: str
    status: Literal["queued", "running", "completed", "failed"]
    message: str
    result: ProblemExplanation | None = None
    video_url: str | None = None
    error: str | None = None

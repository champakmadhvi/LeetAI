"""Validated contracts shared by the 27-agent workflow."""
from __future__ import annotations
from typing import Any,Literal
from pydantic import BaseModel,Field
class AgentResult(BaseModel):
    agent_id:int=Field(ge=1,le=27)
    status:Literal["completed","needs_revision","blocked"]="completed"
    artifact:dict[str,Any]=Field(default_factory=dict)
    limitations:list[str]=Field(default_factory=list)
class AgentContext(BaseModel):
    problem:dict[str,Any]=Field(default_factory=dict)
    language:str="python"
    prior_artifacts:dict[str,Any]=Field(default_factory=dict)
class ReleaseEvidence(BaseModel):
    schema_valid:bool=False
    code_tests_passed:bool=False
    trace_verified:bool=False
    visual_qa_passed:bool=False
    audio_sync_passed:bool=False
    video_valid:bool=False
    critic_passed:bool=False
    evaluator_passed:bool=False

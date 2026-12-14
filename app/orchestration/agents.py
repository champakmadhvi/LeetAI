"""Twenty-seven independently configurable specialist agents."""
from __future__ import annotations
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any
from app.providers.router import get_llm_router
from app.orchestration.contracts import AgentResult

@dataclass(frozen=True)
class AgentSpec:
    id: int
    name: str
    task: str
    tools: tuple[str, ...]
    layer: int

AGENT_SPECS = (
 AgentSpec(1,"Router","Normalize the request and select the workflow.",("workflow_registry",),1),
 AgentSpec(2,"Learner Model","Infer learner level only from supplied history.",("learner_repository",),1),
 AgentSpec(3,"Curriculum Planner","Sequence prerequisites, objectives and lesson sections.",("curriculum_templates",),1),
 AgentSpec(4,"Knowledge Retrieval","Normalize authoritative LeetCode source facts.",("leetcode_api","http_cache"),2),
 AgentSpec(5,"Problem Parser","Extract statement, examples, constraints and input/output contract.",("html_parser","pydantic"),2),
 AgentSpec(6,"Pattern Recognizer","Identify DSA patterns and candidate approaches.",("dsa_taxonomy",),2),
 AgentSpec(7,"Solution Architect","Design algorithms, code drafts, invariants and trade-offs.",("language_templates","ast_inspection"),2),
 AgentSpec(8,"Code Executor","Run candidate code only through isolated execution service.",("sandbox_executor",),2),
 AgentSpec(9,"Complexity and Proof","Derive complexity bounds and correctness arguments.",("static_analysis",),2),
 AgentSpec(10,"Pedagogy","Choose teaching strategy, pacing and analogy depth.",("teaching_templates",),3),
 AgentSpec(11,"Script Writer","Write spoken narration linked to lesson sections.",("script_schema",),3),
 AgentSpec(12,"Hint","Create progressive non-spoiler hints.",("dsa_taxonomy",),3),
 AgentSpec(13,"Misconception and Debug","Find common errors and counterexamples.",("sandbox_executor","test_generator"),3),
 AgentSpec(14,"Practice Generator","Create related exercises and edge-case candidates.",("leetcode_api","test_generator"),3),
 AgentSpec(15,"Assessment","Create checks for understanding and mastery signals.",("assessment_schema",),3),
 AgentSpec(16,"Visual Planner","Translate lesson concepts into visual scene intentions.",("manim_components","remotion_components"),4),
 AgentSpec(17,"Trace Generator","Describe exact state transitions from executed instrumentation.",("sandbox_executor","trace_schema"),4),
 AgentSpec(18,"Scene Compiler","Compile a renderer-neutral scene graph.",("scene_schema",),4),
 AgentSpec(19,"Animation Code Generator","Generate renderer-specific source from validated scene data.",("manim","remotion"),4),
 AgentSpec(20,"Render and Repair","Render in a bounded worker and diagnose failures.",("render_worker","ffmpeg"),4),
 AgentSpec(21,"Visual QA","Inspect sampled frames against expected scene state.",("opencv","ffmpeg","vision_model"),4),
 AgentSpec(22,"Voice and Sync","Synthesize speech and align subtitles and scene timing.",("tts_provider","ffmpeg"),4),
 AgentSpec(23,"Composer","Mux video, voice and subtitles into the final package.",("ffmpeg","artifact_store"),4),
 AgentSpec(24,"Dialogue","Answer lesson-grounded follow-up questions.",("lesson_retrieval",),5),
 AgentSpec(25,"Interactive Visualizer","Map playback events to deterministic visualization state.",("player_state",),5),
 AgentSpec(26,"Critic","Review correctness, pedagogy, narration and visual QA evidence.",("evaluation_rubric",),6),
 AgentSpec(27,"Evaluator","Apply release gates and route revisions.",("release_gates",),6),
)

class SpecialistAgent:
    """One role, prompt, and capability allow-list; no arbitrary tool execution."""
    def __init__(self, spec: AgentSpec):
        self.spec=spec
        self.model=get_llm_router().get_chat_model()
    def run(self, context: dict[str,Any]) -> dict[str,Any]:
        from langchain_core.messages import HumanMessage,SystemMessage
        payload={"agent_id":self.spec.id,"agent":self.spec.name,"task":self.spec.task,"permitted_tools":self.spec.tools,"context":context,"output_contract":{"agent_id":self.spec.id,"status":"completed","artifact":{},"limitations":[]}}
        response=self.model.invoke([SystemMessage(content="You are one bounded LeetAI specialist. Use only supplied context. Never claim tools ran unless their results are present. Return one JSON object only."),HumanMessage(content=json.dumps(payload,ensure_ascii=False,default=str))])
        content=response.content if hasattr(response,"content") else str(response)
        if isinstance(content,list): content="".join(x.get("text","") if isinstance(x,dict) else str(x) for x in content)
        raw=str(content).strip()
        if raw.startswith("\x60\x60\x60"): raw=raw.split("\n",1)[1].rsplit("\x60\x60\x60",1)[0].strip()
        result=json.loads(raw)
        if not isinstance(result,dict): raise ValueError(f"{self.spec.name} must return a JSON object")
        result["agent_id"]=self.spec.id
        result.setdefault("status","completed")
        result.setdefault("artifact",{})
        result.setdefault("limitations",[])
        return AgentResult.model_validate(result).model_dump()

AGENTS={spec.id:SpecialistAgent(spec) for spec in AGENT_SPECS}
def run_layer(layer:int,context:dict[str,Any],max_workers:int=3)->list[dict[str,Any]]:
    specs=[s for s in AGENT_SPECS if s.layer==layer]
    with ThreadPoolExecutor(max_workers=max(1,min(max_workers,len(specs)))) as pool:
        futures=[pool.submit(AGENTS[s.id].run,context) for s in specs]
        return [f.result() for f in futures]

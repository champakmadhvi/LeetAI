"""End-to-end worker pipeline for the new agent, trace, media and QA services.

A generated artifact is not automatically considered verified. In particular,
LeetCode class-method solutions need an executable harness before code/trace
release gates can pass.
"""
from __future__ import annotations
import asyncio,json
from pathlib import Path
from app.services.leetcode import fetch_problem
from app.agents import ProblemAnalysisAgent,SolutionReviewAgent,NarrationAgent
from app.orchestration.graph import run_full_workflow
from app.execution.trace import trace_python
from app.rendering.remotion import render_remotion
from app.media.voice import synthesize_edge_tts
from app.quality.gates import inspect_video,sample_frame_qa,release_decision
from app.config import get_settings

def generate_lesson(problem_number:int,language:str,job_id:str,render_video:bool=True)->dict:
    root=get_settings().resolved_output_dir()/f"job_{job_id}"
    root.mkdir(parents=True,exist_ok=True)
    problem=asyncio.run(fetch_problem(problem_number)); problem["language"]=language
    (root/"problem.json").write_text(json.dumps(problem,ensure_ascii=False,indent=2),encoding="utf-8")
    # Supervisor executes all 27 bounded specialist roles across six layers.
    workflow=run_full_workflow(problem,language)
    explanation=SolutionReviewAgent.run(ProblemAnalysisAgent().run(problem,language))
    explanation.narration=NarrationAgent.run(explanation)
    (root/"explanation.json").write_text(explanation.model_dump_json(indent=2),encoding="utf-8")
    (root/"agent_artifacts.json").write_text(json.dumps(workflow.get("artifacts",{}),ensure_ascii=False,indent=2,default=str),encoding="utf-8")
    selected=next((a for a in explanation.approaches if a.name.casefold()==explanation.recommended_approach.casefold()),explanation.approaches[-1])
    trace=trace_python(selected.code) if language=="python" else {"executed":False,"error":"trace_backend_supports_python_only"}
    (root/"trace.json").write_text(json.dumps(trace,ensure_ascii=False,indent=2),encoding="utf-8")
    # A LeetCode class/function source without a generated invocation harness is not a valid test run.
    has_entrypoint=language=="python" and ("if __name__" in selected.code or "input(" in selected.code)
    code_tests_passed=False
    if render_video:
        beats=[b.model_dump() for b in explanation.animation_beats]
        if not beats: beats=[{"focus":f"Lesson section {i+1}","visual":segment[:160],"narration":segment,"duration":5} for i,segment in enumerate(explanation.narration)]
        video=Path(render_remotion(root,beats))
        audio_sync={"ok":False,"reason":"TTS and word-level timing require a configured provider; subtitles are approximate"}
        try:
            audio=asyncio.run(synthesize_edge_tts(explanation.narration,root/"audio"))
            audio_sync={"ok":False,"reason":"TTS generated; mux/word-level alignment still needs validation","audio":audio}
        except Exception as exc: audio_sync={"ok":False,"reason":str(exc)[:1000]}
        visual=sample_frame_qa(video,root/"qa")
        video_meta=inspect_video(video)
    else:
        video=None; audio_sync={"ok":False,"reason":"rendering_not_requested"}; visual={"passed":False,"issues":["rendering_not_requested"]}; video_meta={"passed":False,"issues":["rendering_not_requested"]}
    evidence={
      "schema_valid":True,
      "code_tests_passed":code_tests_passed,
      "trace_verified":bool(trace.get("executed") and trace.get("step_count",0)>0 and has_entrypoint),
      "visual_qa_passed":bool(visual.get("passed") and visual.get("semantic_review")=="passed"),
      "audio_sync_passed":bool(audio_sync.get("ok") and audio_sync.get("word_aligned") is True),
      "video_valid":bool(video_meta.get("passed")),
    }
    decision=release_decision(evidence)
    report={"job_id":job_id,"problem_number":problem_number,"title":explanation.title,"agent_count":27,"agent_artifacts":str(root/"agent_artifacts.json"),"trace":str(root/"trace.json"),"video_path":str(video) if video else None,"audio":audio_sync,"visual_qa":visual,"video_inspection":video_meta,"release":decision,"run_dir":str(root)}
    (root/"release.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
    return report

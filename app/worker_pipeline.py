"""End-to-end LeetAI worker pipeline with strict evidence-based release."""
from __future__ import annotations
import asyncio,html,json,re,os
from pathlib import Path
from app.services.leetcode import fetch_problem
from app.agents import ProblemAnalysisAgent,SolutionReviewAgent,NarrationAgent
from app.orchestration.graph import run_full_workflow,AGENT_COUNT
from app.orchestration.agents import AGENTS
from app.execution.sandbox import execute
from app.execution.trace import trace_python
from app.rendering.remotion import render_remotion
from app.media.voice import synthesize_edge_tts,mux_audio_video
from app.quality.gates import inspect_video,sample_frame_qa,semantic_frame_review,release_decision
from app.config import get_settings

def _official_examples(statement:str)->list[dict]:
    text=html.unescape(re.sub(r"<[^>]+>"," ",statement or ""))
    text=re.sub(r"\s+"," ",text)
    pattern=r"Input:\s*(.*?)\s*Output:\s*(.*?)(?=\s*Explanation:|\s*Example\s+\d+\s*:|\s*Constraints\s*:|$)"
    return [{"input":m.group(1).strip(),"output":m.group(2).strip()} for m in re.finditer(pattern,text,re.I)]

def _json_marker(stdout:str,marker:str):
    line=next((line[len(marker):] for line in reversed(stdout.splitlines()) if line.startswith(marker)),None)
    return json.loads(line) if line else None

def _agent_passed(result:dict,field:str)->bool:
    artifact=result.get("artifact",{}) if isinstance(result,dict) else {}
    value=artifact.get(field)
    return value is True or str(value).lower() in {"pass","passed","approve","approved"}

def generate_lesson(problem_number:int,language:str,job_id:str,render_video:bool=True)->dict:
    root=get_settings().resolved_output_dir()/f"job_{job_id}"
    root.mkdir(parents=True,exist_ok=True)
    problem=asyncio.run(fetch_problem(problem_number)); problem["language"]=language
    (root/"problem.json").write_text(json.dumps(problem,ensure_ascii=False,indent=2),encoding="utf-8")
    workflow=run_full_workflow(problem,language)
    explanation=SolutionReviewAgent.run(ProblemAnalysisAgent().run(problem,language))
    explanation.narration=NarrationAgent.run(explanation)
    (root/"explanation.json").write_text(explanation.model_dump_json(indent=2),encoding="utf-8")
    artifacts=workflow.get("artifacts",{})
    (root/"agent_artifacts.json").write_text(json.dumps(artifacts,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
    selected=next((a for a in explanation.approaches if a.name.casefold()==explanation.recommended_approach.casefold()),explanation.approaches[-1])
    tests={"passed":False,"reason":"No verified invocation harness"}
    trace={"executed":False,"steps":[],"error":"No verified invocation harness"}
    if language=="python":
        examples=_official_examples(problem.get("content",""))
        harness_agent=AGENTS[8].run({"instruction":"Create a self-contained Python test harness for the provided LeetCode Solution code. Include the candidate source verbatim, instantiate Solution, invoke the correct method for every official example, compare actual output to the official expected output, and print exactly one JSON line prefixed LEETAI_TESTS:. Return harness_source in artifact. Do not invent examples or expected values. If signature/inputs cannot be determined, set artifact.harness_source to an empty string.","candidate_code":selected.code,"official_examples":examples,"problem_statement_html":problem.get("content",""),"language":language})
        harness=(harness_agent.get("artifact") or {}).get("harness_source","")
        if harness and examples:
            try:
                executed=execute(harness,"python",timeout=10)
                parsed=_json_marker(executed.get("stdout",""),"LEETAI_TESTS:") if executed.get("ok") else None
                tests={"passed":bool(parsed and parsed.get("all_passed") is True and len(parsed.get("cases",[]))>=len(examples)),"execution":executed,"report":parsed,"official_examples":len(examples)}
                if tests["passed"]:
                    try: trace=trace_python(harness,max_steps=300)
                    except Exception as exc: trace={"executed":False,"steps":[],"error":str(exc)[:1000]}
            except Exception as exc:
                tests={"passed":False,"reason":str(exc)[:1000],"official_examples":len(examples),"harness_created":True}
        else:
            tests={"passed":False,"reason":"Harness or parseable official examples unavailable","official_examples":len(examples),"harness_created":bool(harness)}
    (root/"tests.json").write_text(json.dumps(tests,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
    (root/"trace.json").write_text(json.dumps(trace,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
    video=None; audio_sync={"ok":False,"reason":"rendering_not_requested"}
    visual={"passed":False,"issues":["rendering_not_requested"],"semantic_review":"not_performed"}
    video_meta={"passed":False,"issues":["rendering_not_requested"]}
    if render_video:
        audio=None
        try: audio=asyncio.run(synthesize_edge_tts(explanation.narration,root/"audio",voice=os.getenv("TTS_VOICE","en-US-AriaNeural")))
        except Exception as exc: audio_sync={"ok":False,"reason":str(exc)[:1000]}
        base_beats=[b.model_dump() for b in explanation.animation_beats]
        durations=(audio or {}).get("segment_durations",[])
        beats=[]
        for i,segment in enumerate(explanation.narration):
            beat=dict(base_beats[i]) if i<len(base_beats) else {"focus":f"Lesson section {i+1}","visual":segment[:160]}
            beat["narration"]=segment
            if i<len(durations): beat["duration"]=durations[i]
            beats.append(beat)
        if not beats: beats=[{"focus":"Lesson","visual":explanation.title,"narration":explanation.statement,"duration":5}]
        rendered=Path(render_remotion(root,beats))
        frames=sample_frame_qa(rendered,root/"qa")
        visual=semantic_frame_review(frames.get("frames",[]),beats) if frames.get("passed") else frames
        # One bounded automatic repair attempt: shorten overflowing text and re-render.
        if not visual.get("passed"):
            repaired=[]
            for beat in beats:
                item=dict(beat); item["focus"]=str(item.get("focus","Lesson"))[:60]; item["visual"]=str(item.get("visual",""))[:100]; item["narration"]=str(item.get("narration",""))[:240]; repaired.append(item)
            rendered=Path(render_remotion(root,repaired,root/"repaired-preview.mp4"))
            frames=sample_frame_qa(rendered,root/"qa-retry")
            visual=semantic_frame_review(frames.get("frames",[]),repaired) if frames.get("passed") else frames
            visual["repair_attempted"]=True
        final_video=rendered
        if audio:
            try:
                final_video=Path(mux_audio_video(rendered,audio["audio_path"],root/"final.mp4"))
                video_duration=inspect_video(final_video).get("duration_seconds",0)
                audio_sync={"ok":bool(audio.get("timing_verified") and abs(video_duration-audio.get("total_duration_seconds",0))<=0.5),"word_aligned":False,"audio":audio,"video_duration_seconds":video_duration,"note":"Measured segment-level alignment; no word-level timestamps"}
            except Exception as exc: audio_sync={"ok":False,"reason":str(exc)[:1000],"audio":audio}
        video=final_video
        video_meta=inspect_video(video)
    media_context={"problem":problem,"beats":beats if render_video else [],"rendered_video":str(video) if video else None,"video_inspection":video_meta,"audio_sync":audio_sync,"visual_qa":visual,"tests":tests,"trace":trace}
    render_agent=AGENTS[20].run({"instruction":"Review the actual render result and repair history. Return artifact.passed true only if the render completed and video metadata is valid; list repair suggestions otherwise.","media":media_context})
    visual_agent=AGENTS[21].run({"instruction":"Review the actual sampled-frame and multimodal QA report. Return artifact.passed true only if semantic visual review completed and found no blocking issues.","media":media_context})
    voice_agent=AGENTS[22].run({"instruction":"Review the measured TTS segment timing and video duration. Return artifact.passed true only if audio and video durations align and subtitles have measured segment timing.","media":media_context})
    composer_agent=AGENTS[23].run({"instruction":"Review the final composed video and artifact metadata. Return artifact.passed true only if final video exists and ffprobe validation passed.","media":media_context})
    executor_review=AGENTS[8].run({"instruction":"Review this actual Docker sandbox execution report. Set artifact.passed true only if every official example was run and matched its expected output. Do not infer success from generated source alone.","execution_report":tests})
    trace_agent=AGENTS[17].run({"instruction":"Review the captured line/local trace. Set artifact.passed true only if it came from an executed sandbox harness and contains non-empty actual state snapshots.","trace":trace,"tests":tests})
    code_tests_passed=tests.get("passed") is True and _agent_passed(executor_review,"passed")
    trace_verified=bool(trace.get("executed") and trace.get("step_count",0)>0 and code_tests_passed and _agent_passed(trace_agent,"passed"))
    evidence={"schema_valid":True,"code_tests_passed":code_tests_passed,"trace_verified":trace_verified,"visual_qa_passed":visual.get("passed") is True and visual.get("semantic_review")=="completed" and _agent_passed(visual_agent,"passed"),"audio_sync_passed":audio_sync.get("ok") is True and _agent_passed(voice_agent,"passed"),"video_valid":video_meta.get("passed") is True and _agent_passed(composer_agent,"passed") and _agent_passed(render_agent,"passed")}
    critic=AGENTS[26].run({"instruction":"Critique the actual evidence. Set artifact.passed=true only if every required evidence item passes; list issues with severity and evidence.","evidence":evidence,"problem":problem,"solution":selected.model_dump(),"visual_qa":visual})
    critic_passed=_agent_passed(critic,"passed")
    preliminary=release_decision({**evidence,"critic_passed":critic_passed,"evaluator_passed":False})
    evaluator=AGENTS[27].run({"instruction":"Apply the release gates. Set artifact.decision to approved only if every required gate passes and critic passed. Otherwise blocked. Do not waive missing evidence.","evidence":evidence,"critic":critic,"preliminary_release":preliminary})
    evaluator_passed=str((evaluator.get("artifact") or {}).get("decision","")).lower() in {"approve","approved","pass","passed"}
    evidence.update({"critic_passed":critic_passed,"evaluator_passed":evaluator_passed})
    decision=release_decision(evidence)
    report={"job_id":job_id,"problem_number":problem_number,"title":explanation.title,"agent_count":AGENT_COUNT,"agent_artifacts":str(root/"agent_artifacts.json"),"tests":tests,"trace":str(root/"trace.json"),"video_path":str(video) if video else None,"audio":audio_sync,"visual_qa":visual,"video_inspection":video_meta,"executor_review":executor_review,"trace_agent":trace_agent,"render_agent":render_agent,"visual_agent":visual_agent,"voice_agent":voice_agent,"composer_agent":composer_agent,"critic":critic,"evaluator":evaluator,"release":decision,"run_dir":str(root)}
    (root/"release.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
    return report

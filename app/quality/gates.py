"""Evidence-based artifact inspection, vision QA and deterministic release gates."""
from __future__ import annotations
import base64,json,shutil,subprocess
from pathlib import Path
from typing import Any
from app.orchestration.contracts import ReleaseEvidence
REQUIRED=("schema_valid","code_tests_passed","trace_verified","visual_qa_passed","audio_sync_passed","video_valid","critic_passed","evaluator_passed")
def inspect_video(video_path:str|Path)->dict[str,Any]:
    path=Path(video_path)
    if not path.is_file() or path.stat().st_size<1024: return {"passed":False,"issues":["video_missing_or_too_small"]}
    if not shutil.which("ffprobe"): return {"passed":False,"issues":["ffprobe_unavailable"],"metadata_verified":False}
    result=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration:stream=codec_type,width,height","-of","json",str(path)],capture_output=True,text=True)
    if result.returncode: return {"passed":False,"issues":["ffprobe_failed"],"stderr":result.stderr[:1000]}
    meta=json.loads(result.stdout); video=next((s for s in meta.get("streams",[]) if s.get("codec_type")=="video"),None); issues=[]
    if not video: issues.append("no_video_stream")
    if video and (video.get("width",0)<640 or video.get("height",0)<360): issues.append("resolution_below_640x360")
    duration=float(meta.get("format",{}).get("duration",0) or 0)
    if duration<=0: issues.append("invalid_duration")
    return {"passed":not issues,"issues":issues,"duration_seconds":duration,"width":video.get("width") if video else None,"height":video.get("height") if video else None,"metadata_verified":True}
def release_decision(evidence:dict[str,Any])->dict[str,Any]:
    evidence=ReleaseEvidence.model_validate(evidence).model_dump()
    failed=[key for key in REQUIRED if evidence.get(key) is not True]
    return {"decision":"approved" if not failed else "blocked","passed":not failed,"failed_gates":failed,"evidence":evidence}
def sample_frame_qa(video_path:str|Path,output_dir:str|Path,samples:int=5)->dict[str,Any]:
    try: import cv2
    except ImportError: return {"passed":False,"issues":["opencv_unavailable"],"frames":[]}
    cap=cv2.VideoCapture(str(video_path)); count=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); frames=[]; issues=[]
    if count<=0: cap.release(); return {"passed":False,"issues":["no_decodable_frames"],"frames":[]}
    root=Path(output_dir); root.mkdir(parents=True,exist_ok=True)
    for i in range(max(1,samples)):
        cap.set(cv2.CAP_PROP_POS_FRAMES,min(count-1,int(i*count/max(1,samples)))); ok,frame=cap.read()
        if ok:
            target=root/f"qa_frame_{i:02}.jpg"; cv2.imwrite(str(target),frame); frames.append(str(target))
            if float(frame.mean())<2.0: issues.append(f"near_black_frame_{i}")
    cap.release()
    return {"passed":bool(frames) and not issues,"issues":issues,"frames":frames,"semantic_review":"pending"}
def semantic_frame_review(frames:list[str],beats:list[dict[str,Any]])->dict[str,Any]:
    if not frames: return {"passed":False,"issues":["no_frames"]}
    try:
        from langchain_core.messages import HumanMessage,SystemMessage
        from app.providers.router import get_llm_router
        parts=[{"type":"text","text":"Review these sampled frames from a programming lesson. Compare visible content to intended beats. Check legibility, clipping, blank frames and whether the displayed state plausibly matches the beat. Return JSON only with passed:boolean, issues:string[], repair_suggestions:string[]. Intended beats: "+json.dumps(beats[:8],ensure_ascii=False)}]
        for frame in frames[:4]:
            encoded=base64.b64encode(Path(frame).read_bytes()).decode("ascii")
            parts.append({"type":"image_url","image_url":{"url":"data:image/jpeg;base64,"+encoded}})
        response=get_llm_router().get_chat_model().invoke([SystemMessage(content="You are a strict visual QA reviewer. Do not infer unseen details. Fail if text is clipped, unreadable, blank, or unrelated. Return JSON only."),HumanMessage(content=parts)])
        raw=response.content if hasattr(response,"content") else str(response)
        if isinstance(raw,list): raw="".join(x.get("text","") if isinstance(x,dict) else str(x) for x in raw)
        raw=str(raw).strip()
        if raw.startswith(chr(96)*3): raw=raw.split("\n",1)[1].rsplit(chr(96)*3,1)[0].strip()
        result=json.loads(raw)
        return {"passed":result.get("passed") is True,"issues":result.get("issues",[]),"repair_suggestions":result.get("repair_suggestions",[]),"semantic_review":"completed"}
    except Exception as exc:
        return {"passed":False,"issues":[f"vision_review_unavailable: {str(exc)[:300]}"],"semantic_review":"failed"}

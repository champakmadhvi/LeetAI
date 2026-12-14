"""Remotion project generation and rendering adapter."""
from __future__ import annotations
import json,shutil,subprocess
from pathlib import Path
from typing import Any
COMPONENT='''import React from "react";\nimport {AbsoluteFill,Sequence,useCurrentFrame,interpolate} from "remotion";\ntype Beat={focus:string;visual:string;narration:string;duration?:number};\nexport const LeetAILesson:React.FC<{beats:Beat[]}> = ({beats}) => { const frame=useCurrentFrame(); let start=0; return <AbsoluteFill style={{background:"#0b1020",color:"white",fontFamily:"Arial",padding:72}}>{beats.map((beat,i)=>{const duration=Math.max(75,Math.round((beat.duration||5)*30));const from=start;start+=duration;return <Sequence key={i} from={from} durationInFrames={duration}><div style={{opacity:interpolate(frame,[0,12],[0,1],{extrapolateRight:"clamp"}),height:"100%",display:"flex",flexDirection:"column",justifyContent:"center"}}><h2 style={{color:"#65a7ff"}}>STEP {String(i+1).padStart(2,"0")} · {beat.focus}</h2><div style={{border:"2px solid #4ed6c2",borderRadius:20,padding:48,fontSize:42}}>{beat.visual}</div><p style={{fontSize:28,lineHeight:1.4}}>{beat.narration}</p></div></Sequence>})}</AbsoluteFill>};\n'''
def create_project(run_dir:str|Path,beats:list[dict[str,Any]])->Path:
    root=Path(run_dir)/"remotion"; (root/"src").mkdir(parents=True,exist_ok=True)
    (root/"src/LeetAILesson.tsx").write_text(COMPONENT,encoding="utf-8")
    (root/"beats.json").write_text(json.dumps(beats,ensure_ascii=False,indent=2),encoding="utf-8")
    (root/"src/index.tsx").write_text('import React from "react"; import {Composition,registerRoot} from "remotion"; import {LeetAILesson} from "./LeetAILesson"; const beats=require("../beats.json"); const Root=()=> <Composition id="LeetAILesson" component={LeetAILesson} durationInFrames={Math.max(90,beats.reduce((s:number,b:any)=>s+Math.max(75,Math.round((b.duration||5)*30)),0))} fps={30} width={1280} height={720} defaultProps={{beats}}/>; registerRoot(Root);\n',encoding="utf-8")
    (root/"package.json").write_text(json.dumps({"private":True,"scripts":{"render":"remotion render src/index.tsx LeetAILesson out.mp4"},"dependencies":{"@remotion/cli":"^4.0.0","remotion":"^4.0.0","react":"^18.3.1","react-dom":"^18.3.1"}},indent=2),encoding="utf-8")
    return root
def render_remotion(run_dir:str|Path,beats:list[dict[str,Any]],output:str|Path|None=None)->str:
    if not shutil.which("npm"): raise RuntimeError("Node.js and npm are required for Remotion rendering")
    root=create_project(run_dir,beats); target=Path(output) if output else root/"out.mp4"
    subprocess.run(["npm","install","--no-audit","--no-fund"],cwd=root,check=True,timeout=600)
    subprocess.run(["npx","remotion","browser","ensure"],cwd=root,check=True,timeout=600)
    subprocess.run(["npx","remotion","render","src/index.tsx","LeetAILesson",str(target)],cwd=root,check=True,timeout=1200)
    return str(target)

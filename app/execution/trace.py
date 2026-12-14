"""Exact Python line/local snapshots, executed only inside the Docker sandbox."""
from __future__ import annotations
import json
from app.execution.sandbox import execute

def trace_python(source:str,stdin:str="",max_steps:int=300)->dict:
    if len(source)>50000: raise ValueError("Trace source is too large")
    # The generated wrapper executes inside the same networkless, resource-limited container.
    wrapper = '''import sys,io,json,contextlib\nsrc=json.loads(sys.stdin.readline())\nlimit=int(sys.stdin.readline())\nevents=[]; count=0; output=io.StringIO(); error=None\ndef tracer(frame,event,arg):\n global count\n if event=="line" and frame.f_code.co_filename=="<candidate>":\n  count+=1\n  if count>limit: raise RuntimeError("trace step limit exceeded")\n  events.append({"step":count,"line":frame.f_lineno,"locals":{k:repr(v)[:240] for k,v in frame.f_locals.items() if not k.startswith("__")}})\n return tracer\ntry:\n code=compile(src,"<candidate>","exec")\n with contextlib.redirect_stdout(output),contextlib.redirect_stderr(output):\n  sys.settrace(tracer); exec(code,{"__name__":"__main__"})\nexcept Exception as exc: error=type(exc).__name__+": "+str(exc)\nfinally: sys.settrace(None)\nprint("LEETAI_TRACE:"+json.dumps({"executed":error is None,"steps":events,"stdout":output.getvalue()[:6000],"error":error,"step_count":len(events)}))\n'''
    # Candidate source and limit are encoded as data, not shell text.
    payload=json.dumps(source)+"\n"+str(max(1,min(max_steps,300)))+"\n"+stdin
    result=execute(wrapper,"python",stdin=payload,timeout=10)
    if not result.get("ok"): return {"executed":False,"steps":[],"error":result.get("stderr") or result.get("phase"),"sandbox":result}
    marker=next((line[len("LEETAI_TRACE:"):] for line in result["stdout"].splitlines() if line.startswith("LEETAI_TRACE:")),None)
    if marker is None: return {"executed":False,"steps":[],"error":"trace_output_missing","sandbox":result}
    trace=json.loads(marker); trace["sandbox"]=result.get("isolation"); return trace

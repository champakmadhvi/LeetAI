"""Docker-backed code sandbox. No unsafe host-execution fallback is provided."""
from __future__ import annotations
import json,shutil,subprocess,tempfile
from pathlib import Path
from typing import Any
IMAGES={"python":"python:3.11-alpine","javascript":"node:22-alpine","java":"eclipse-temurin:21-jdk","cpp":"gcc:14"}
def execute(source:str,language:str,stdin:str="",timeout:int=8)->dict[str,Any]:
    if language not in IMAGES: raise ValueError("Unsupported language")
    if not shutil.which("docker"): return {"ok":False,"phase":"sandbox_unavailable","stderr":"Docker is required; refusing to execute untrusted code on the API host."}
    if not source or len(source)>100_000: raise ValueError("Source is empty or exceeds 100 KB")
    with tempfile.TemporaryDirectory(prefix="leetai-code-") as tmp:
        root=Path(tmp); ext={"python":"py","javascript":"js","java":"java","cpp":"cpp"}[language]
        filename={"java":"Main.java"}.get(language,"main."+ext); (root/filename).write_text(source,encoding="utf-8")
        if language=="python": command=["python","-I","/workspace/"+filename]
        elif language=="javascript": command=["node","--disable-proto=throw","/workspace/"+filename]
        elif language=="java": command=["sh","-c","javac /workspace/Main.java -d /tmp/classes && java -Xmx128m -cp /tmp/classes Main"]
        else: command=["sh","-c","g++ -std=c++17 -O2 /workspace/main.cpp -o /tmp/main && /tmp/main"]
        docker=["docker","run","--rm","--network=none","--read-only","--cap-drop=ALL","--security-opt=no-new-privileges","--pids-limit=48","--memory=256m","--cpus=1","--ulimit","cpu=5:5","--ulimit","fsize=8388608:8388608","--tmpfs","/tmp:rw,noexec,nosuid,size=32m","--mount",f"type=bind,src={root},dst=/workspace,readonly","--workdir","/tmp","--interactive",IMAGES[language],*command]
        try:
            result=subprocess.run(docker,input=stdin,text=True,capture_output=True,timeout=min(max(timeout,1),15))
            return {"ok":result.returncode==0,"phase":"run","returncode":result.returncode,"stdout":result.stdout[:12000],"stderr":result.stderr[:4000],"isolation":"docker_network_none_readonly_root_limited_resources"}
        except subprocess.TimeoutExpired: return {"ok":False,"phase":"timeout","stdout":"","stderr":"Sandbox execution time limit exceeded"}

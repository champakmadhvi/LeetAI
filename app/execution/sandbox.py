"""Docker-backed sandbox. No unsafe host-execution fallback is provided.

Source is base64-transported as an argument so the Docker daemon may run remotely
(e.g. in the isolated sandboxd service) without needing the API worker's temp path.
"""
from __future__ import annotations
import base64,shutil,subprocess
from typing import Any
IMAGES={"python":"python:3.11-alpine","javascript":"node:22-alpine","java":"eclipse-temurin:21-jdk","cpp":"gcc:14"}
def execute(source:str,language:str,stdin:str="",timeout:int=8)->dict[str,Any]:
    if language not in IMAGES: raise ValueError("Unsupported language")
    if not shutil.which("docker"): return {"ok":False,"phase":"sandbox_unavailable","stderr":"Docker CLI is required; refusing to execute untrusted code on the API host."}
    if not source or len(source)>32000: raise ValueError("Source is empty or exceeds 32 KB sandbox transport limit")
    encoded=base64.b64encode(source.encode("utf-8")).decode("ascii")
    if language=="python":
        command=["python","-I","-c",f"import base64;exec(compile(base64.b64decode('{encoded}'),'<candidate>','exec'))"]
    elif language=="javascript":
        command=["node","-e",f"eval(Buffer.from('{encoded}','base64').toString('utf8'))"]
    elif language=="java":
        command=["sh","-c",f"printf %s {encoded} | base64 -d > /tmp/Main.java && javac /tmp/Main.java -d /tmp/classes && java -Xmx128m -cp /tmp/classes Main"]
    else:
        command=["sh","-c",f"printf %s {encoded} | base64 -d > /tmp/main.cpp && g++ -std=c++17 -O2 /tmp/main.cpp -o /tmp/main && /tmp/main"]
    docker=["docker","run","--rm","--network=none","--read-only","--cap-drop=ALL","--security-opt=no-new-privileges","--pids-limit=48","--memory=256m","--cpus=1","--user=65534:65534","--ulimit","cpu=5:5","--ulimit","fsize=8388608:8388608","--tmpfs","/tmp:rw,nosuid,size=32m,mode=1777","--interactive",IMAGES[language],*command]
    try:
        result=subprocess.run(docker,input=stdin,text=True,capture_output=True,timeout=min(max(timeout,1),15))
        return {"ok":result.returncode==0,"phase":"run","returncode":result.returncode,"stdout":result.stdout[:12000],"stderr":result.stderr[:4000],"isolation":"docker_network_none_readonly_root_limited_resources"}
    except subprocess.TimeoutExpired: return {"ok":False,"phase":"timeout","stdout":"","stderr":"Sandbox execution time limit exceeded"}

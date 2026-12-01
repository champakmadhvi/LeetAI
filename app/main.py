import asyncio
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.agents import ProblemAnalysisAgent, SolutionReviewAgent, NarrationAgent
from app.animation.renderer import render_video
from app.config import get_settings
from app.jobs import job_store
from app.models import GenerateRequest, JobStatus
from app.providers.router import get_llm_router
from app.services.leetcode import fetch_problem

app = FastAPI(title="LeetAI", version="0.1.0")
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
OUTPUT_DIR = Path(get_settings().output_dir).resolve()
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", response_class=HTMLResponse)
async def home():
    return (STATIC_DIR / "index.html").read_text(encoding="utf-8")


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "providers": get_llm_router().available_summary(),
        "manim_enabled": get_settings().manim_render_enabled,
    }


def run_generation(job_id: str, request: GenerateRequest):
    job_store.update(job_id, status="running", message="Fetching LeetCode problem")
    try:
        problem = asyncio.run(fetch_problem(request.problem_number))
        job_store.update(job_id, message="Generating approaches and narration")
        explanation = ProblemAnalysisAgent().run(problem, request.language)
        explanation = SolutionReviewAgent.run(explanation)
        explanation.narration = NarrationAgent.run(explanation)
        video_url = None
        if request.render_video:
            job_store.update(job_id, message="Rendering Manim scene")
            video_path = render_video(problem, str(OUTPUT_DIR), get_settings().manim_quality)
            job_store.update(job_id, video_path=video_path)
            video_url = f"/api/jobs/{job_id}/video"
        job_store.update(
            job_id, status="completed", message="Explanation generated",
            result=explanation, video_url=video_url
        )
    except Exception as exc:
        job_store.update(
            job_id, status="failed", message="Generation failed", error=str(exc)[:1200]
        )


@app.post("/api/generate", response_model=JobStatus)
async def generate(request: GenerateRequest):
    if request.render_video and not get_settings().manim_render_enabled:
        raise HTTPException(
            status_code=400,
            detail="Video rendering is disabled. Install Manim and set MANIM_RENDER_ENABLED=true.",
        )
    job_id = job_store.create()
    job_store.executor.submit(run_generation, job_id, request)
    return job_store.get(job_id)


@app.get("/api/jobs/{job_id}", response_model=JobStatus)
async def get_job(job_id: str):
    job = job_store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.get("/api/jobs/{job_id}/video")
async def get_video(job_id: str):
    if job_store.get(job_id) is None:
        raise HTTPException(status_code=404, detail="Job not found")
    path = job_store.video_path(job_id)
    if not path or not Path(path).is_file():
        raise HTTPException(status_code=404, detail="Video is not available")
    return FileResponse(path, media_type="video/mp4", filename="leetcode_explanation.mp4")

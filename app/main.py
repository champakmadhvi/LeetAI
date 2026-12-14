import asyncio
import json
import re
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

app = FastAPI(title="LeetAI", version="0.2.0")
STATIC_DIR = Path(__file__).resolve().parent / "static"
RUNS_DIR = get_settings().resolved_output_dir()
RUNS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_") or "problem"


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_reports(run_dir: Path, problem: dict, explanation) -> None:
    _write_json(run_dir / "problem" / "source.json", problem)
    _write_json(run_dir / "analysis" / "explanation.json", explanation.model_dump())
    lines = [
        f"# {problem.get('questionFrontendId', '')}. {explanation.title}", "",
        f"**Difficulty:** {explanation.difficulty}", "", "## Problem",
        explanation.statement, "",
    ]
    if explanation.input_output_contract:
        lines += ["## Input / output contract", explanation.input_output_contract, ""]
    if explanation.constraints:
        lines += ["## Constraints", *[f"- {item}" for item in explanation.constraints], ""]
    for index, approach in enumerate(explanation.approaches, start=1):
        lines += [
            f"## Approach {index}: {approach.name}", "", approach.intuition, "",
            "### Algorithm",
            *[f"{i}. {step}" for i, step in enumerate(approach.algorithm, 1)], "",
            f"### Code ({problem.get('language', 'requested language')})",
            "```", approach.code, "```", "",
            "### Correctness", approach.correctness, "",
            f"**Time:** `{approach.time_complexity}` — {approach.time_complexity_reasoning}", "",
            f"**Auxiliary space:** `{approach.space_complexity}` — {approach.space_complexity_reasoning}", "",
        ]
        if approach.code_walkthrough:
            lines += [
                "### Code walkthrough",
                *[f"{i}. {step}" for i, step in enumerate(approach.code_walkthrough, 1)], "",
            ]
    for case in explanation.examples + explanation.edge_cases:
        lines += [
            f"### {case.label}", f"Input: `{case.input}`",
            f"Expected: `{case.expected_output}`", case.explanation, "",
        ]
        if case.steps:
            lines += ["Dry run:"]
            lines += [
                f"- Step {step.step}: {step.action} — `{step.state}`"
                for step in case.steps
            ]
            lines.append("")
    (run_dir / "analysis" / "explanation.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )


def run_generation(job_id: str, request: GenerateRequest):
    run_dir = RUNS_DIR / f"lc_{request.problem_number:04d}_{_slug(job_id[:8])}"
    run_dir.mkdir(parents=True, exist_ok=False)
    job_store.update(
        job_id, status="running", message="Fetching LeetCode problem",
        run_dir=str(run_dir),
    )
    try:
        problem = asyncio.run(fetch_problem(request.problem_number))
        problem["language"] = request.language
        _write_json(run_dir / "request.json", request.model_dump())
        job_store.update(
            job_id, message="Generating approaches, dry runs and visual teaching beats"
        )
        explanation = SolutionReviewAgent.run(
            ProblemAnalysisAgent().run(problem, request.language)
        )
        explanation.narration = NarrationAgent.run(explanation)
        _write_reports(run_dir, problem, explanation)
        _write_json(
            run_dir / "storyboard" / "beats.json",
            [beat.model_dump() for beat in explanation.animation_beats],
        )
        video_url = None
        if request.render_video:
            job_store.update(job_id, message="Rendering the isolated Manim scene")
            video_path = render_video(
                problem, run_dir, get_settings().manim_quality, explanation
            )
            job_store.update(job_id, video_path=video_path)
            video_url = f"/api/jobs/{job_id}/video"
        _write_json(run_dir / "metadata.json", {
            "job_id": job_id,
            "problem_number": request.problem_number,
            "title": explanation.title,
            "language": request.language,
            "video_path": (
                str(run_dir / "video" / "leetcode_explanation.mp4")
                if video_url else None
            ),
        })
        job_store.update(
            job_id, status="completed", message="Explanation generated",
            result=explanation, video_url=video_url,
        )
    except Exception as exc:
        _write_json(run_dir / "error.json", {"error": str(exc)[:3000]})
        job_store.update(
            job_id, status="failed", message="Generation failed",
            error=str(exc)[:1200],
        )


@app.get("/", response_class=HTMLResponse)
async def home():
    return (STATIC_DIR / "index.html").read_text(encoding="utf-8")


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "providers": get_llm_router().available_summary(),
        "manim_enabled": get_settings().manim_render_enabled,
        "output_dir": str(RUNS_DIR),
    }


@app.post("/api/generate", response_model=JobStatus)
async def generate(request: GenerateRequest):
    if request.render_video and not get_settings().manim_render_enabled:
        raise HTTPException(
            status_code=400,
            detail=(
                "Video rendering is disabled. Set MANIM_RENDER_ENABLED=true "
                "after installing Manim dependencies."
            ),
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
    return FileResponse(
        path, media_type="video/mp4", filename="leetcode_explanation.mp4"
    )


# New durable queue API; legacy endpoints remain available during migration.
from app.infra.api import router as async_generation_router
app.include_router(async_generation_router)

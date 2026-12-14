"""Versioned API endpoints backed by Celery, Redis and PostgreSQL."""
from __future__ import annotations
from uuid import uuid4
from fastapi import APIRouter,HTTPException
from fastapi.responses import FileResponse
from pathlib import Path
from pydantic import BaseModel,Field
from app.infra.database import init_db,SessionLocal,JobRecord
from app.infra.tasks import generate_lesson_task
router=APIRouter(prefix="/api/v2",tags=["async-generation"])
class AsyncGenerateRequest(BaseModel):
    problem_number:int=Field(ge=1,le=4000)
    language:str=Field(default="python",pattern="^(python|java|cpp|javascript)$")
class AsyncJobResponse(BaseModel):
    job_id:str
    status:str
    message:str
    error:str|None=None
    artifacts:dict={}
@router.post("/generate",response_model=AsyncJobResponse,status_code=202)
def enqueue_generation(request:AsyncGenerateRequest):
    init_db(); job_id=str(uuid4())
    with SessionLocal() as db:
        db.add(JobRecord(id=job_id,status="queued",problem_number=request.problem_number,language=request.language,message="Queued for agent workflow",artifacts={}))
        db.commit()
    try:
        generate_lesson_task.delay(job_id,request.problem_number,request.language)
    except Exception as exc:
        with SessionLocal() as db:
            row=db.get(JobRecord,job_id); row.status="failed"; row.error=f"Queue unavailable: {exc}"[:1000]; db.commit()
        raise HTTPException(status_code=503,detail="Background queue unavailable")
    return AsyncJobResponse(job_id=job_id,status="queued",message="Queued for 27-agent generation")
@router.get("/jobs/{job_id}",response_model=AsyncJobResponse)
def read_async_job(job_id:str):
    init_db()
    with SessionLocal() as db:
        row=db.get(JobRecord,job_id)
        if row is None: raise HTTPException(status_code=404,detail="Job not found")
        return AsyncJobResponse(job_id=row.id,status=row.status,message=row.message,error=row.error,artifacts=row.artifacts or {})

@router.get("/jobs/{job_id}/video")
def download_async_video(job_id:str):
    init_db()
    with SessionLocal() as db:
        row=db.get(JobRecord,job_id)
        if row is None: raise HTTPException(status_code=404,detail="Job not found")
        path=(row.artifacts or {}).get("video_path")
        if not path or not Path(path).is_file(): raise HTTPException(status_code=404,detail="Video is not available")
        return FileResponse(path,media_type="video/mp4",filename="leetai-explanation.mp4")

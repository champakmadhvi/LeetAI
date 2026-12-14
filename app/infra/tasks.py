"""Asynchronous lesson generation task with durable artifact manifest."""
from uuid import uuid4
from app.infra.celery_app import celery_app
from app.infra.database import init_db,SessionLocal,JobRecord,ArtifactRecord
@celery_app.task(bind=True,name="leetai.generate_lesson",autoretry_for=(ConnectionError,),retry_backoff=True,retry_kwargs={"max_retries":2})
def generate_lesson_task(self,job_id:str,problem_number:int,language:str="python"):
    init_db()
    with SessionLocal() as db:
        row=db.get(JobRecord,job_id)
        if row is None: raise ValueError("Unknown job id")
        row.status="running"; row.message="Worker accepted generation"; db.commit()
    try:
        from app.worker_pipeline import generate_lesson
        result=generate_lesson(problem_number,language,job_id)
        with SessionLocal() as db:
            row=db.get(JobRecord,job_id)
            row.status="completed" if result.get("release",{}).get("decision")=="approved" else "blocked"; row.message="Release approved" if row.status=="completed" else "Pipeline finished; release gates blocked publication"; row.artifacts=result
            for key in ("video_path","agent_artifacts","trace","run_dir"):
                uri=result.get(key)
                if uri:
                    db.add(ArtifactRecord(id=str(uuid4()),job_id=job_id,kind=key,uri=str(uri),metadata_json={"release":result.get("release",{}).get("decision","unknown")}))
            db.commit()
        return result
    except Exception as exc:
        with SessionLocal() as db:
            row=db.get(JobRecord,job_id)
            if row is not None:
                row.status="failed"; row.error=str(exc)[:4000]; row.message="Generation failed"; db.commit()
        raise

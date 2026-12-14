"""Asynchronous lesson generation task."""
from app.infra.celery_app import celery_app
from app.infra.database import init_db,SessionLocal,JobRecord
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
            row=db.get(JobRecord,job_id); row.status="completed"; row.message="Pipeline completed; release decision is in artifacts"; row.artifacts=result; db.commit()
        return result
    except Exception as exc:
        with SessionLocal() as db:
            row=db.get(JobRecord,job_id); row.status="failed"; row.error=str(exc)[:4000]; row.message="Generation failed"; db.commit()
        raise

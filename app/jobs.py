from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from uuid import uuid4

from app.models import JobStatus


class JobStore:
    def __init__(self):
        self._jobs: dict[str, JobStatus] = {}
        self._videos: dict[str, str] = {}
        self._run_dirs: dict[str, str] = {}
        self._lock = Lock()
        self.executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="leetai")

    def create(self) -> str:
        job_id = str(uuid4())
        with self._lock:
            self._jobs[job_id] = JobStatus(
                job_id=job_id, status="queued", message="Waiting to start"
            )
        return job_id

    def update(self, job_id: str, **changes):
        video_path = changes.pop("video_path", None)
        run_dir = changes.pop("run_dir", None)
        with self._lock:
            if video_path:
                self._videos[job_id] = video_path
            if run_dir:
                self._run_dirs[job_id] = run_dir
            self._jobs[job_id] = self._jobs[job_id].model_copy(update=changes)

    def get(self, job_id: str):
        with self._lock:
            return self._jobs.get(job_id)

    def video_path(self, job_id: str):
        with self._lock:
            return self._videos.get(job_id)

    def run_dir(self, job_id: str):
        with self._lock:
            return self._run_dirs.get(job_id)


job_store = JobStore()

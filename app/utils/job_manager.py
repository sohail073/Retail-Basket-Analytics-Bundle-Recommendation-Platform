from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from threading import Lock
import os
import traceback
import uuid


MAX_WORKERS = max(2, min(8, (os.cpu_count() or 2)))


@dataclass
class JobState:
    future: Future
    status: str
    error: str | None = None


_executor = ThreadPoolExecutor(max_workers=MAX_WORKERS, thread_name_prefix="basketwise-job")
_jobs: dict[str, JobState] = {}
_jobs_lock = Lock()


def submit_job(fn, *args, **kwargs) -> str:
    """Submit a background job and return its public job ID."""
    job_id = uuid.uuid4().hex

    def _wrapped():
        try:
            return fn(*args, **kwargs)
        except Exception as exc:  # pragma: no cover - defensive wrapper
            raise RuntimeError(f"{exc}\n\n{traceback.format_exc()}") from exc

    future = _executor.submit(_wrapped)
    with _jobs_lock:
        _jobs[job_id] = JobState(future=future, status="running")
    return job_id


def get_job_state(job_id: str | None) -> dict:
    """Return normalized job status for the given job ID."""
    if not job_id:
        return {"status": "missing"}

    with _jobs_lock:
        state = _jobs.get(job_id)

    if state is None:
        return {"status": "missing"}

    if state.future.done():
        try:
            result = state.future.result()
        except Exception as exc:
            error_message = str(exc)
            with _jobs_lock:
                state.status = "failed"
                state.error = error_message
            return {"status": "failed", "error": error_message}

        with _jobs_lock:
            state.status = "completed"
        return {"status": "completed", "result": result}

    return {"status": "running"}


def clear_job(job_id: str | None) -> None:
    """Forget a completed or abandoned job."""
    if not job_id:
        return
    with _jobs_lock:
        _jobs.pop(job_id, None)

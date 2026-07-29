"""RQ enqueue operations shared by the API."""

import os
from uuid import uuid4

from rq import Queue, Retry

from config.redis import redis_connection
from services.training_jobs import execute_training, mark_job_failed


QUEUE_NAME = os.getenv("TRAINING_QUEUE_NAME", "training")
JOB_TIMEOUT_SECONDS = int(os.getenv("TRAINING_JOB_TIMEOUT_SECONDS", "3600"))
JOB_RETRY_COUNT = int(os.getenv("TRAINING_JOB_RETRY_COUNT", "2"))


def training_queue() -> Queue:
    return Queue(QUEUE_NAME, connection=redis_connection())


def enqueue_training(job_id: str) -> str:
    rq_id = f"training:{job_id}:{uuid4().hex[:8]}"
    job = training_queue().enqueue(
        execute_training,
        job_id,
        job_id=rq_id,
        meta={"training_job_id": job_id},
        retry=Retry(max=JOB_RETRY_COUNT, interval=[10, 30]),
        job_timeout=JOB_TIMEOUT_SECONDS,
        result_ttl=86400,
        failure_ttl=604800,
        on_failure=mark_job_failed,
    )
    return job.id


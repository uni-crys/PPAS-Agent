"""Worker-side training job lifecycle persisted in MongoDB."""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import pandas as pd
from rq import get_current_job

from config.database import (
    collection_name_etf_data,
    collection_name_trained_models,
    collection_name_training_jobs,
)
from config.logging import job_id_context
from services.market_data import ensure_market_data_current
from services.training import train_model


logger = logging.getLogger(__name__)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def update_job(job_id: str, **values: Any) -> None:
    values["updated_at"] = utc_now()
    collection_name_training_jobs.update_one({"id": job_id}, {"$set": values})


def filtered_rows(stock: str, start_date: str, end_date: str):
    document = collection_name_etf_data.find_one({"filename": stock})
    if not document or not document.get("data"):
        raise ValueError(f"MongoDB 找不到 {stock} 的 ETF 資料")
    start = pd.to_datetime(start_date)
    end = pd.to_datetime(end_date)
    rows = []
    for row in document["data"]:
        trade_date = pd.to_datetime(row.get("trade_date"), errors="coerce")
        if not pd.isna(trade_date) and start <= trade_date <= end:
            rows.append(row)
    rows.sort(key=lambda row: pd.to_datetime(row["trade_date"]))
    return rows


def execute_training(job_id: str) -> None:
    """RQ entrypoint. Exceptions are re-raised so RQ retry policy applies."""
    token = job_id_context.set(job_id)
    rq_job = get_current_job()
    try:
        job = collection_name_training_jobs.find_one({"id": job_id})
        if not job:
            logger.warning("Training job document no longer exists")
            return

        attempt = int(job.get("attempt", 0)) + 1
        update_job(
            job_id,
            status="running",
            progress=max(5, int(job.get("progress", 0))),
            error=None,
            attempt=attempt,
            started_at=utc_now(),
            worker_job_id=rq_job.id if rq_job else None,
        )
        collection_name_trained_models.update_one(
            {"id": job["model_id"]},
            {"$set": {"status": "training", "error": None, "updated_at": utc_now()}},
        )
        logger.info("Training job started", extra={"job_id": job_id})

        ensure_market_data_current("before_model_training")
        rows = filtered_rows(
            job["stock"],
            job["training_period"]["start"],
            job["training_period"]["end"],
        )
        metrics, artifact_uri = train_model(
            job["model_id"],
            job["model_type"],
            rows,
            job["hyperparameters"],
            lambda value: update_job(job_id, progress=int(value)),
        )
        completed_at = utc_now()
        update_job(
            job_id,
            status="succeeded",
            progress=100,
            metrics=metrics,
            artifact_uri=artifact_uri,
            completed_at=completed_at,
        )
        collection_name_trained_models.update_one(
            {"id": job["model_id"]},
            {
                "$set": {
                    "status": "ready",
                    "metrics": metrics,
                    "artifact_uri": artifact_uri,
                    "updated_at": completed_at,
                }
            },
        )
        logger.info("Training job succeeded", extra={"job_id": job_id})
    except Exception as error:
        # RQ decrements retries after this function raises, so this value describes
        # whether another automatic attempt is expected.
        retries_left = int(getattr(rq_job, "retries_left", 0) or 0)
        will_retry = retries_left > 0
        status = "retrying" if will_retry else "failed"
        update_job(
            job_id,
            status=status,
            error=f"{type(error).__name__}: {error}",
            completed_at=None if will_retry else utc_now(),
        )
        job = collection_name_training_jobs.find_one({"id": job_id})
        if job:
            collection_name_trained_models.update_one(
                {"id": job["model_id"]},
                {
                    "$set": {
                        "status": "training" if will_retry else "failed",
                        "error": f"{type(error).__name__}: {error}",
                        "updated_at": utc_now(),
                    }
                },
            )
        logger.exception("Training job attempt failed", extra={"job_id": job_id})
        raise
    finally:
        job_id_context.reset(token)


def mark_job_failed(
    rq_job, connection, exc_type, exc_value, traceback
) -> Optional[bool]:
    """RQ failure callback, including hard timeouts/work-horse termination."""
    job_id = (rq_job.meta or {}).get("training_job_id")
    if not job_id:
        return None
    retries_left = int(getattr(rq_job, "retries_left", 0) or 0)
    if retries_left > 0:
        return None
    error = f"{getattr(exc_type, '__name__', 'WorkerError')}: {exc_value}"
    update_job(job_id, status="failed", error=error, completed_at=utc_now())
    job = collection_name_training_jobs.find_one({"id": job_id})
    if job:
        collection_name_trained_models.update_one(
            {"id": job["model_id"]},
            {"$set": {"status": "failed", "error": error, "updated_at": utc_now()}},
        )
    return None


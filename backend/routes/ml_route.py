"""Persistent model training, deployment, and inference API."""

import asyncio
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional
from uuid import uuid4

import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from pymongo import DESCENDING

from config.database import (
    collection_name_etf_data,
    collection_name_predictions,
    collection_name_trained_models,
    collection_name_training_jobs,
)
from services.training import ARTIFACT_ROOT, predict_model, train_model
from services.market_data import (
    ensure_market_data_current,
    start_market_data_scheduler,
    stop_market_data_scheduler,
)


router = APIRouter(prefix="/api", tags=["ML lifecycle"])

MODEL_NAMES = {
    "TR": "Transformer",
    "NN": "2-Layer Neural Network",
    "LR": "Linear Regression",
    "AR": "ARIMA",
}
DEFAULT_STOCKS = ["0050", "0052", "0056", "00632R", "00679B", "00878"]
active_tasks: Dict[str, asyncio.Task] = {}


class TrainingJobCreate(BaseModel):
    user: str = "demo"
    model_type: Literal["TR", "NN", "LR", "AR"]
    stocks: List[str] = Field(min_length=1, max_length=6)
    start_date: str
    end_date: str
    hyperparameters: Dict[str, Any] = Field(default_factory=dict)
    note: str = ""


class PredictionCreate(BaseModel):
    model_id: str
    target_date: str


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def without_mongo_id(document: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not document:
        return document
    result = dict(document)
    result.pop("_id", None)
    return result


def supported_stocks() -> List[str]:
    stocks = collection_name_etf_data.distinct("filename")
    return sorted(stocks) if stocks else DEFAULT_STOCKS


def update_job(job_id: str, **values):
    values["updated_at"] = utc_now()
    collection_name_training_jobs.update_one(
        {"id": job_id}, {"$set": values}
    )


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


async def execute_training(job_id: str) -> None:
    job = without_mongo_id(collection_name_training_jobs.find_one({"id": job_id}))
    if not job:
        return
    update_job(job_id, status="running", progress=5, error=None)
    collection_name_trained_models.update_one(
        {"id": job["model_id"]},
        {"$set": {"status": "training", "updated_at": utc_now()}},
    )
    try:
        await asyncio.to_thread(
            ensure_market_data_current, "before_model_training"
        )
        rows = await asyncio.to_thread(
            filtered_rows,
            job["stock"],
            job["training_period"]["start"],
            job["training_period"]["end"],
        )
        loop = asyncio.get_running_loop()

        def report_progress(value: int):
            loop.call_soon_threadsafe(
                lambda: update_job(job_id, progress=int(value))
            )

        metrics, artifact_uri = await asyncio.to_thread(
            train_model,
            job["model_id"],
            job["model_type"],
            rows,
            job["hyperparameters"],
            report_progress,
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
    except Exception as error:
        update_job(
            job_id,
            status="failed",
            error=str(error),
            completed_at=utc_now(),
        )
        collection_name_trained_models.update_one(
            {"id": job["model_id"]},
            {
                "$set": {
                    "status": "failed",
                    "error": str(error),
                    "updated_at": utc_now(),
                }
            },
        )
    finally:
        active_tasks.pop(job_id, None)


def dispatch(job_id: str):
    task = asyncio.create_task(execute_training(job_id))
    active_tasks[job_id] = task


@router.on_event("startup")
async def initialize_ml_storage():
    await asyncio.to_thread(
        collection_name_training_jobs.create_index, "id", unique=True
    )
    await asyncio.to_thread(
        collection_name_trained_models.create_index, "id", unique=True
    )
    await asyncio.to_thread(
        collection_name_predictions.create_index, "id", unique=True
    )
    interrupted = await asyncio.to_thread(
        lambda: list(
            collection_name_training_jobs.find(
                {"status": {"$in": ["queued", "running"]}}, {"id": 1}
            )
        )
    )
    for job in interrupted:
        dispatch(job["id"])
    start_market_data_scheduler()


@router.on_event("shutdown")
async def shutdown_market_data_scheduler():
    await stop_market_data_scheduler()


@router.get("/catalog")
async def get_catalog():
    return {
        "models": [
            {"code": code, "name": name} for code, name in MODEL_NAMES.items()
        ],
        "stocks": await asyncio.to_thread(supported_stocks),
    }


@router.post("/training-jobs", status_code=202)
async def create_training_jobs(payload: TrainingJobCreate):
    if payload.start_date >= payload.end_date:
        raise HTTPException(status_code=422, detail="結束日期必須晚於開始日期")
    available = await asyncio.to_thread(supported_stocks)
    unknown = [stock for stock in payload.stocks if stock not in available]
    if unknown:
        raise HTTPException(
            status_code=422, detail=f"MongoDB 沒有以下股票資料：{', '.join(unknown)}"
        )

    created = []
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    for stock in payload.stocks:
        job_id = str(uuid4())
        model_id = f"{payload.model_type}-{stock}-{timestamp}-{job_id[:4]}"
        now = utc_now()
        model = {
            "id": model_id,
            "model_type": payload.model_type,
            "model_name": MODEL_NAMES[payload.model_type],
            "stock": stock,
            "user": payload.user,
            "status": "queued",
            "deployment_status": "offline",
            "training_period": {
                "start": payload.start_date,
                "end": payload.end_date,
            },
            "hyperparameters": payload.hyperparameters,
            "note": payload.note,
            "metrics": None,
            "artifact_uri": None,
            "created_at": now,
            "updated_at": now,
        }
        job = {
            "id": job_id,
            "model_id": model_id,
            "model_type": payload.model_type,
            "model_name": MODEL_NAMES[payload.model_type],
            "stock": stock,
            "status": "queued",
            "progress": 0,
            "training_period": model["training_period"],
            "hyperparameters": payload.hyperparameters,
            "metrics": None,
            "artifact_uri": None,
            "error": None,
            "created_at": now,
            "updated_at": now,
        }
        await asyncio.to_thread(collection_name_trained_models.insert_one, model)
        await asyncio.to_thread(collection_name_training_jobs.insert_one, job)
        created.append(without_mongo_id(job))
        dispatch(job_id)
    return {"jobs": created}


@router.get("/training-jobs")
async def list_training_jobs():
    cursor = collection_name_training_jobs.find().sort("created_at", DESCENDING)
    jobs = await asyncio.to_thread(lambda: [without_mongo_id(item) for item in cursor])
    return {"jobs": jobs}


@router.get("/training-jobs/{job_id}")
async def get_training_job(job_id: str):
    job = await asyncio.to_thread(
        collection_name_training_jobs.find_one, {"id": job_id}
    )
    if not job:
        raise HTTPException(status_code=404, detail="找不到訓練任務")
    return without_mongo_id(job)


@router.post("/training-jobs/{job_id}/retry", status_code=202)
async def retry_training_job(job_id: str):
    job = await asyncio.to_thread(
        collection_name_training_jobs.find_one, {"id": job_id}
    )
    if not job:
        raise HTTPException(status_code=404, detail="找不到訓練任務")
    if job_id in active_tasks:
        raise HTTPException(status_code=409, detail="任務仍在執行")
    update_job(job_id, status="queued", progress=0, error=None)
    dispatch(job_id)
    return without_mongo_id(
        collection_name_training_jobs.find_one({"id": job_id})
    )


@router.get("/models")
async def list_models(
    model_type: Optional[str] = None,
    stock: Optional[str] = None,
    deployment_status: Optional[str] = None,
):
    query: Dict[str, Any] = {}
    if model_type:
        query["model_type"] = model_type
    if stock:
        query["stock"] = stock
    if deployment_status:
        query["deployment_status"] = deployment_status
    cursor = collection_name_trained_models.find(query).sort(
        "created_at", DESCENDING
    )
    models = await asyncio.to_thread(
        lambda: [without_mongo_id(item) for item in cursor]
    )
    return {"models": models}


@router.post("/models/{model_id}/deploy")
async def deploy_model(model_id: str):
    model = collection_name_trained_models.find_one({"id": model_id})
    if not model:
        raise HTTPException(status_code=404, detail="找不到模型")
    if model["status"] != "ready" or not model.get("artifact_uri"):
        raise HTTPException(status_code=409, detail="模型尚未完成訓練")
    if not Path(model["artifact_uri"]).exists():
        raise HTTPException(status_code=409, detail="模型 artifact 不存在")
    collection_name_trained_models.update_one(
        {"id": model_id},
        {"$set": {"deployment_status": "online", "updated_at": utc_now()}},
    )
    return without_mongo_id(
        collection_name_trained_models.find_one({"id": model_id})
    )


@router.post("/models/{model_id}/undeploy")
async def undeploy_model(model_id: str):
    result = collection_name_trained_models.update_one(
        {"id": model_id},
        {"$set": {"deployment_status": "offline", "updated_at": utc_now()}},
    )
    if not result.matched_count:
        raise HTTPException(status_code=404, detail="找不到模型")
    return without_mongo_id(
        collection_name_trained_models.find_one({"id": model_id})
    )


@router.delete("/models/{model_id}")
async def delete_model(model_id: str):
    model = collection_name_trained_models.find_one({"id": model_id})
    if not model:
        raise HTTPException(status_code=404, detail="找不到模型")
    if model["deployment_status"] == "online":
        raise HTTPException(status_code=409, detail="請先將模型下架")
    artifact_uri = model.get("artifact_uri")
    if artifact_uri:
        artifact_path = Path(artifact_uri).resolve()
        artifact_root = ARTIFACT_ROOT.resolve()
        if artifact_path.is_relative_to(artifact_root):
            artifact_path.unlink(missing_ok=True)
    collection_name_training_jobs.delete_many({"model_id": model_id})
    collection_name_trained_models.delete_one({"id": model_id})
    return {"deleted": True, "model_id": model_id}


@router.post("/predictions")
async def create_prediction(payload: PredictionCreate):
    model = collection_name_trained_models.find_one({"id": payload.model_id})
    if not model:
        raise HTTPException(status_code=404, detail="找不到模型")
    if model["deployment_status"] != "online":
        raise HTTPException(status_code=409, detail="模型尚未部署")
    await asyncio.to_thread(
        ensure_market_data_current, "before_model_prediction"
    )
    document = collection_name_etf_data.find_one(
        {"filename": model["stock"]}, {"data": {"$slice": -1}}
    )
    if not document or not document.get("data"):
        raise HTTPException(status_code=409, detail="找不到最新行情資料")
    latest = document["data"][-1]
    latest_date = date.fromisoformat(str(latest["trade_date"])[:10])
    target_date = date.fromisoformat(payload.target_date)
    if target_date <= latest_date:
        raise HTTPException(
            status_code=422,
            detail=f"預測日期必須晚於最新行情日期 {latest_date.isoformat()}",
        )
    business_steps = max(
        1,
        int(
            np.busday_count(
                latest_date.isoformat(),
                target_date.isoformat(),
            )
        ),
    )
    if business_steps > 30:
        raise HTTPException(
            status_code=422,
            detail="目前單次最多預測未來 30 個交易日",
        )
    predicted_price = await asyncio.to_thread(
        predict_model,
        model["artifact_uri"],
        model["model_type"],
        business_steps,
    )
    reference_price = float(latest["close_price"])
    change = ((predicted_price - reference_price) / reference_price) * 100
    prediction = {
        "id": str(uuid4()),
        "model_id": payload.model_id,
        "stock": model["stock"],
        "target_date": payload.target_date,
        "market_data_date": latest_date.isoformat(),
        "horizon_business_days": business_steps,
        "reference_price": round(reference_price, 2),
        "predicted_price": round(float(predicted_price), 2),
        "predicted_change_percent": round(float(change), 2),
        "confidence": model.get("metrics", {}).get("accuracy"),
        "message": "此結果由已訓練模型產生；不構成投資建議。",
        "created_at": utc_now(),
    }
    collection_name_predictions.insert_one(prediction)
    return without_mongo_id(prediction)


@router.get("/predictions")
async def list_predictions(model_id: Optional[str] = None):
    query = {"model_id": model_id} if model_id else {}
    cursor = collection_name_predictions.find(query).sort(
        "created_at", DESCENDING
    ).limit(100)
    predictions = await asyncio.to_thread(
        lambda: [without_mongo_id(item) for item in cursor]
    )
    return {"predictions": predictions}

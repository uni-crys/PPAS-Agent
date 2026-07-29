"""Persistent model training, deployment, and inference API."""

import asyncio
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional
from uuid import uuid4

import numpy as np
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from pymongo import DESCENDING

from config.database import (
    collection_name_etf_data,
    collection_name_predictions,
    collection_name_trained_models,
    collection_name_training_jobs,
)
from services.job_queue import enqueue_training
from services.training_jobs import update_job
from services.training import ARTIFACT_ROOT, predict_model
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
        try:
            rq_job_id = await asyncio.to_thread(enqueue_training, job_id)
            update_job(job_id, worker_job_id=rq_job_id)
        except Exception as error:
            update_job(
                job_id,
                status="failed",
                error=f"QueueUnavailable: {error}",
                completed_at=utc_now(),
            )
            collection_name_trained_models.update_one(
                {"id": model_id},
                {
                    "$set": {
                        "status": "failed",
                        "error": "Training queue unavailable",
                        "updated_at": utc_now(),
                    }
                },
            )
            raise HTTPException(
                status_code=503, detail="訓練佇列目前無法使用"
            ) from error
        created.append(
            without_mongo_id(
                collection_name_training_jobs.find_one({"id": job_id})
            )
        )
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
    if job.get("status") in {"queued", "running", "retrying"}:
        raise HTTPException(status_code=409, detail="任務仍在執行或等待重試")
    update_job(
        job_id,
        status="queued",
        progress=0,
        error=None,
        completed_at=None,
    )
    try:
        rq_job_id = await asyncio.to_thread(enqueue_training, job_id)
        update_job(job_id, worker_job_id=rq_job_id)
    except Exception as error:
        update_job(job_id, status="failed", error=f"QueueUnavailable: {error}")
        raise HTTPException(status_code=503, detail="訓練佇列目前無法使用") from error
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

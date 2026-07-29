import uvicorn
import asyncio
import logging
import time
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from config.database import client as mongo_client
from config.logging import configure_logging, request_id_context
from config.redis import redis_connection
from routes.route import router as base_router
from routes.agent_route import router as ai_agent_router
from routes.ml_route import router as ml_router

configure_logging()
logger = logging.getLogger(__name__)

app = FastAPI(title = "PAAS Agent")

origins = [
    '*',
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost",
        "http://127.0.0.1",
        "http://localhost:3000", # 如果你本地還有在跑開發版
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def request_context(request: Request, call_next):
    supplied_request_id = request.headers.get("x-request-id", "")
    request_id = (
        supplied_request_id
        if supplied_request_id and len(supplied_request_id) <= 128
        else str(uuid4())
    )
    token = request_id_context.set(request_id)
    started = time.monotonic()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["x-request-id"] = request_id
        return response
    finally:
        logger.info(
            "HTTP request completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": status_code,
                "duration_ms": round((time.monotonic() - started) * 1000, 2),
            },
        )
        request_id_context.reset(token)


# 註冊路由
# base_router 是原本處理 signup/login/pushmodel 的路由
app.include_router(base_router)
# ai_agent_router 是處理 Gemini 對話的路由
app.include_router(ai_agent_router)
# 統一的模型生命週期 API；目前提供可完整操作的 UI 原型流程
app.include_router(ml_router)

@app.get("/")
async def root():
    return {"status": "running", "version": "2.0 - Agent Integrated"}

@app.get("/health", include_in_schema=False)
async def health():
    return {"status": "healthy"}


@app.get("/ready", include_in_schema=False)
async def ready():
    checks = {"mongodb": False, "redis": False}
    try:
        await asyncio.to_thread(mongo_client.admin.command, "ping")
        checks["mongodb"] = True
    except Exception:
        logger.warning("MongoDB readiness check failed")
    try:
        checks["redis"] = bool(
            await asyncio.to_thread(redis_connection().ping)
        )
    except Exception:
        logger.warning("Redis readiness check failed")
    if not all(checks.values()):
        return JSONResponse(
            status_code=503, content={"status": "not_ready", "checks": checks}
        )
    return {"status": "ready", "checks": checks}

if __name__ == '__main__':
    # 使用 reload=True 方便開發
    uvicorn.run("main:app", host='0.0.0.0', port=8000, reload=True)

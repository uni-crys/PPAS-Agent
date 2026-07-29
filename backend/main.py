import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from routes.route import router as base_router
from routes.agent_route import router as ai_agent_router
from routes.ml_route import router as ml_router

load_dotenv()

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

if __name__ == '__main__':
    # 使用 reload=True 方便開發
    uvicorn.run("main:app", host='0.0.0.0', port=8000, reload=True)

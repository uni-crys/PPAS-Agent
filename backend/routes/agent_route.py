from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel
import logging

# 設定基礎日誌，確保訊息能正確輸出到終端機
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

class ChatRequest(BaseModel):
    user_input: str

@router.post("/api/agent/chat")
async def chat_with_agent(request: ChatRequest, x_user_account: str = Header(None)):
    if not x_user_account:
        raise HTTPException(status_code=400, detail="Missing x-user-account header")

    try:
        # 延遲載入，避免缺少 Agent 金鑰時阻擋其他 API 啟動。
        from agents.core import etf_agent_executor

        # 關鍵修改：在 config 中加入 "verbose": True
        # 這會強制 Runnable 鏈條在執行時開啟詳細日誌
        config = {
            "configurable": {"session_id": x_user_account},
            "verbose": True 
        }
        
        # 打印收到請求的日誌，方便在終端機定位
        logger.info(f"收到來自用戶 {x_user_account} 的請求: {request.user_input}")
        
        # 執行 Agent
        response = etf_agent_executor.invoke(
            {"input": request.user_input}, 
            config=config
        )
        
        return {
            "status": "success", 
            "reply": response["output"],
            "account": x_user_account
        }
    except Exception as e:
        logger.error(f"Agent 執行出錯: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

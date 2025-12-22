from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel
from agents.core import etf_agent_executor

router = APIRouter()

# 定義請求體格式
class ChatRequest(BaseModel):
    user_input: str

@router.post("/api/agent/chat")
async def chat_with_agent(request: ChatRequest, x_user_account: str = Header(None)):
    """
    x_user_account 會從前端 Header 傳入，用作 Session ID。
    """
    if not x_user_account:
        # 如果沒登入或沒傳 Header，報錯
        raise HTTPException(status_code=400, detail="Missing x-user-account header")

    try:
        # 設定 MongoDB 記憶的 session_id
        config = {"configurable": {"session_id": x_user_account}}
        
        # 呼叫 Agent (注意：現在不傳空的 chat_history，RunnableWithMessageHistory 會自動處理)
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
        raise HTTPException(status_code=500, detail=str(e))
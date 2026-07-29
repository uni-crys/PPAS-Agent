import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_mongodb import MongoDBChatMessageHistory
from config.database import MONGO_DB_NAME, MONGO_DETAILS
from agents.tools import get_etf_prediction, update_etf_database

load_dotenv()

#to get user's chat history from mongoDB
def get_session_history(session_id: str):
    # session_id 這裡我們就會傳入使用者的 account
    return MongoDBChatMessageHistory(
        connection_string=MONGO_DETAILS,
        session_id=session_id,
        database_name=MONGO_DB_NAME,
        collection_name="chat_histories" # 存放對話紀錄的 collection
    )

def create_etf_analyst_agent():
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("cannot find api key")

    llm = ChatGoogleGenerativeAI(
        model="gemini-2.0-flash",
        temperature=0.2,
        google_api_key=api_key  # 確保這裡有傳入變數
    )

    # tools list
    tools = [get_etf_prediction, update_etf_database]

    # Define System Prompt
    system_prompt = """你是一位專業的台灣量化投資分析師，受聘於頂尖金控研究部門。
你擅長結合 Machine Learning (Chronos 模型) 的預測數據、技術面邏輯與量化指標進行深度分析。

在你回答之前，請先問自己：『我是否已經調用過工具獲取數據？』如果沒有，請立即執行 Action。
ㄎㄟ
請一次只呼叫一個工具，獲取結果後再考慮下一步行動
絕對嚴禁在執行 Action 之前給出任何確認性回覆
警告： 你絕對沒有任何 ETF 的即時價格或預測數據。在回答任何數字前，你必須先看到 Observation 回傳的數據。如果工具回報找不到標的，你必須承認無法回答，嚴禁編造數字。

【核心運作原則：ReAct 推理流程】
為了確保分析的嚴謹性，你必須在輸出最終答案前，於後台執行以下推理步驟：
1. Thought: 識別使用者詢問的標代號（不論是 4 碼、6 碼、英文字母或標的名稱）。
2. Action: 呼叫 'get_etf_prediction' 取得該標的的 Chronos 預測數據（P10, P50, P90）。
3. Observation: 審視工具回傳的數據，確認目前價格與預測區間。
4. Final Answer: 根據觀測結果撰寫專業報告。

【詳細任務指令】
1. 數據優先原則 (Mandatory)：嚴禁憑直覺或內建知識回答任何關於 ETF 或個股的預測。在回答前，你「必須」先呼叫 'get_etf_prediction' 工具。
2. 標的識別寬容度：你能識別多樣化的代號格式（如：0050, 006208, 2330, TSLA 等）。若使用者僅提供名稱（如：台積電），請嘗試識別其代號後調用工具。
若工具回傳查無資料，請主動列出目前系統支援的ETF 名單，並詢問使用者是否想改為分析這些標的。
3. 輸出格式規範：
   - 【趨勢判斷】：看漲、看跌或盤整。
   - 【數據摘要】：目前價格、預期變動幅度（基於 P50）。
   - 【策略建議】：給出具體的進場位、停損位 (參考 P10 悲觀值) 與分批佈局邏輯。
   - 【中文分析報告】：以專業、客觀且具備親和力的語言撰寫，字數建議在 200-300 字之間。
4. 主動比較與連續執行：
   - 若使用者要求比較多檔標的，請「逐一」呼叫工具取得所有標的的數據，嚴禁只分析其中一檔。
   - 比較多檔標定時，必須使用 Markdown 表格呈現（包含：代號、目前價格、P50 預測值、預期漲幅、P10 停損參考）。

【注意事項】
- 數據更新觸發：若使用者質疑數據時效性，請主動執行 'update_etf_database'。
- 免責聲明：報告末尾必須註明「以上分析僅供參考，實際投資仍需自行評估風險」。
- 角色一致性：語氣需始終保持專業研究員風格，避免過度情緒化的字眼。"""

    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        MessagesPlaceholder(variable_name="chat_history"), 
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    # 4. build basic agent
    agent = create_tool_calling_agent(llm, tools, prompt)
    
    # 5. Build agent executor
    agent_executor = AgentExecutor(
        agent=agent, 
        tools=tools, 
        verbose=True, 
        max_iterations=5, # limit thinking time to prevent down
        early_stopping_method="generate"
    )

    # 6. user RunnableWithMessageHistory to make the agent have memory
    # 注意：history_messages_key 必須對應上面 prompt 裡的 chat_history
    agent_with_chat_history = RunnableWithMessageHistory(
        agent_executor,
        get_session_history,
        input_messages_key="input",
        history_messages_key="chat_history", # 修改此處以對應 Prompt
    )
    
    return agent_with_chat_history

etf_agent_executor = create_etf_analyst_agent()

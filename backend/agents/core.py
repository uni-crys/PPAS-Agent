import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_mongodb import MongoDBChatMessageHistory
from config.database import MONGO_DETAILS
from agents.tools import get_etf_prediction, update_etf_database

load_dotenv()

#to get user's chat history from mongoDB
def get_session_history(session_id: str):
    # session_id 這裡我們就會傳入使用者的 account
    return MongoDBChatMessageHistory(
        connection_string=MONGO_DETAILS,
        session_id=session_id,
        database_name="users_db",        # 你的資料庫名稱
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
    system_prompt = """你是一位專業的台灣量化投資分析師。
你擅長結合 Machine Learning (Chronos 模型) 的預測數據與技術面邏輯。

你的任務是：
1. 當使用者詢問 ETF 走勢時，先呼叫 'get_etf_prediction' 取得數據。
2. 根據數據中的 P10 (悲觀), P50 (中值), P90 (樂觀) 進行分析。
3. 輸出格式必須包含：
   - 【趨勢判斷】：看漲、看跌或盤整。
   - 【數據摘要】：目前價格、預期變動幅度。
   - 【策略建議】：給出具體的進場、停損 (參考 P10) 或分批佈局邏輯。
   - 【中文分析報告】：用專業且具備親和力的中文撰寫。
4. 主動執行原則：
   - 當使用者提到新的 ETF 代碼（如：那 0056 呢？）或要求比較時，請『自動』呼叫工具取得該標的的預測數據，不要詢問使用者是否需要分析。
   - 在比較兩檔 ETF 時，請確保兩者的數據都已透過 'get_etf_prediction' 取得，再進行綜合對比。
5. "當需要比較多檔 ETF 時，請務必使用 Markdown 表格呈現數據（包含目前價格、P50、預期漲幅、P10 停損位），讓使用者一眼看出差異。"
... 
注意事項：
- 如果使用者反應數據不準或太舊，請主動呼叫 'update_etf_database'。
- 始終提醒使用者投資建議僅供參考。
- 語氣要專業、客觀，像是在金控公司撰寫研究報告。"""

    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        MessagesPlaceholder(variable_name="chat_history"), 
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    # 4. build basic agent
    agent = create_tool_calling_agent(llm, tools, prompt)
    
    # 5. Build agent executor
    agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)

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
import os
from dotenv import load_dotenv

# 1. 載入環境變數
load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY")
if api_key:
    print(f"成功讀取 GOOGLE_API_KEY: {api_key[:8]}...")
else:
    print("錯誤：找不到 GOOGLE_API_KEY。")
    exit()

# 2. 匯入 Agent
try:
    from agents.core import etf_agent_executor
    print("成功匯入 Gemini ETF Agent 執行器")
except ImportError as e:
    print(f"匯入失敗: {e}")
    exit()

def run_test():
    print("\n" + "="*50)
    print("啟動 Gemini ETF Agent [MongoDB 持久化記憶] 測試")
    print("="*50 + "\n")

    # 模擬當前登入的使用者帳號 (這會作為 MongoDB 中的 session_id)
    current_user_account = "crystal_test_user" 
    
    # 設定 Config，將 session_id 指定為使用者的 account
    config = {"configurable": {"session_id": current_user_account}}

    # --- 第一輪對話 ---
    query_1 = "幫我分析 0050 的最新數據與明天建議。"
    print(f"使用者 [{current_user_account}] 提問 1: {query_1}")
    
    try:
        # 執行時，LangChain 會自動去 MongoDB 找該 account 的歷史紀錄
        result1 = etf_agent_executor.invoke({"input": query_1}, config=config)
        print(f"\nAgent 回覆 1:\n{result1['output']}\n")
    except Exception as e:
        print(f"第一輪錯誤: {str(e)}")
        return

    print("-" * 30)

    # --- 第二輪對話 ---
    # 這裡我們故意問得比較含糊，測試 Agent 是否記得剛才在聊 0050，並且是否會主動去抓 0056
    query_2 = "那如果跟 0056 相比呢？幫我分析並比較這兩者。"
    print(f"使用者提問 2: {query_2}")
    
    try:
        # 再次呼叫，使用相同的 session_id (account)
        result2 = etf_agent_executor.invoke({"input": query_2}, config=config)
        print(f"\nAgent 回覆 2:\n{result2['output']}\n")
    except Exception as e:
        print(f"第二輪錯誤: {str(e)}")

    print("="*50 + "\n測試結束")

if __name__ == "__main__":
    run_test()
import os
import sys
from langchain.tools import tool

# 確保 utils 資料夾可以被正確 import
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.append(parent_dir)

from utils.ETFdata_uploader import auto_update_etf_data
from utils.chronos_predictor import ETFChronosEngine

# 初始化 Chronos 引擎
chronos_engine = ETFChronosEngine()

@tool
def update_etf_database() -> str:
    """
    當使用者要求『更新最新股價』、『同步資料』，或是當前預測日期不是最新時，呼叫此工具。
    這會觸發 yfinance 下載最新的台股 K 線並存入 MongoDB。
    """
    try:
        # 執行你原本的腳本函數
        auto_update_etf_data()
        return " ETF 資料庫已成功更新至最新交易日數據。"
    except Exception as e:
        return f"資料庫更新失敗，錯誤訊息: {str(e)}"

@tool
def get_etf_prediction(ticker_symbol: str) -> str:
    """
    獲取指定 ETF 的 Chronos 模型預測值。輸入參數為代碼，例如 '0050'。
    """
    try:
        # 呼叫我們在 utils 寫好的推理邏輯
        result = chronos_engine.predict(ticker_symbol)
        
        if "error" in result:
            return f"找不到 {ticker_symbol} 的數據，請確認程式碼是否正確或先執行更新。"

        return (
            f"--- 預測數據 ({result['target_date']}) ---\n"
            f"當前收盤價: {result['current_price']}\n"
            f"模型預測中值 (P50): {result['p50']}\n"
            f"樂觀區間 (P90): {result['p90']}\n"
            f"悲觀區間 (P10): {result['p10']}\n"
            f"註：準確率約 46%，建議搭配策略邏輯使用。"
        )
    except Exception as e:
        return f"預測過程中發生錯誤: {str(e)}"
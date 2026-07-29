import os
import sys
from langchain.tools import tool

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
    """
    try:
        result = auto_update_etf_data(dry_run=False)
        if result["failed_tickers"]:
            return (
                f"ETF 資料更新部分失敗：新增 {result['total_new_rows']} 筆，"
                f"失敗 {result['failed_tickers']} 檔。"
            )
        return (
            f"ETF 資料庫更新完成，共新增 {result['total_new_rows']} 筆、"
            f"更新 {result['updated_tickers']} 檔。"
        )
    except Exception as e:
        return f"資料庫更新失敗，錯誤訊息: {str(e)}"

@tool
def get_etf_prediction(ticker_symbol: str) -> str:
    """
    【必須調用】獲取指定標的 (ETF 或股票) 的 Chronos 模型預測值。
    你是絕對無法直接回答的，你『唯一』獲取這些數據的來源就是此工具。
    """
    try:
        # 1. 執行預測
        result = chronos_engine.predict(ticker_symbol)
        
        # 2. 處理查無資料 (動態感知名單)
        if "error" in result:
            # 動態獲取清單，不再寫死
            supported_list = chronos_engine.get_all_supported_tickers()
            
            if not supported_list:
                return f"錯誤：資料庫目前沒有任何支援的標的數據。請聯繫系統管理員。"

            return (
                f"錯誤：資料庫中找不到標的 '{ticker_symbol}' 的預測數據。\n"
                f"【系統當前支援清單】：{', '.join(supported_list)}。\n"
                f"請以此清單告知使用者，並詢問其是否想分析其中的標的，嚴禁提及清單外的股票。"
            )

        # 3. 正常回傳
        return (
            f"--- 預測數據 ({result['target_date']}) ---\n"
            f"標的代號: {ticker_symbol}\n"
            f"當前收盤價: {result['current_price']}\n"
            f"模型預測中值 (P50): {result['p50']}\n"
            f"樂觀區間 (P90): {result['p90']}\n"
            f"悲觀區間 (P10): {result['p10']}\n"
            f"註：模型預測準確率約 46%，建議搭配策略邏輯使用。"
        )
    except Exception as e:
        return f"呼叫預測工具時發生錯誤: {str(e)}"

        # 3. 正常回傳預測數據
        return (
            f"--- 預測數據 ({result['target_date']}) ---\n"
            f"標的代號: {ticker_symbol}\n"
            f"當前收盤價: {result['current_price']}\n"
            f"模型預測中值 (P50): {result['p50']}\n"
            f"樂觀區間 (P90): {result['p90']}\n"
            f"悲觀區間 (P10): {result['p10']}\n"
            f"註：模型於 0050 驗證準確率約 46%，建議搭配策略邏輯使用。"
        )
    except Exception as e:
        return f"預測過程中發生錯誤: {str(e)}"

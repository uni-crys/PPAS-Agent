import numpy as np
import torch
import pandas as pd
from datetime import datetime
from config.database import collection_name_etf_data
from utils.ETFdata_uploader import auto_update_etf_data

class ETFChronosEngine:
    def __init__(self, model_id="amazon/chronos-t5-tiny"):
        self.context_length = 512 

    def get_all_supported_tickers(self):
        """
        動態從 MongoDB 中獲取目前所有支援的標的名單。
        解決「寫死標的」的問題，當你增加新標的到資料庫時，Agent 會自動感知。
        """
        try:
            # 使用 distinct 找出 collection 中所有不重複的 filename (代號)
            tickers = collection_name_etf_data.distinct("filename")
            return tickers if tickers else []
        except Exception as e:
            print(f"獲取支援名單失敗: {str(e)}")
            return []

    def get_latest_data(self, filename: str):
        """從 MongoDB 獲取最近的數據"""
        doc = collection_name_etf_data.find_one(
            {"filename": filename},
            {"data": {"$slice": -self.context_length}}
        )
        if doc:
            # 修正：doc["data"] 是一個 list，最後一筆通常在索引 -1
            last_date_str = doc["data"][-1]["trade_date"]
            if last_date_str != datetime.now().strftime('%Y-%m-%d') and datetime.now().hour >= 14:
                print(f"資料過舊，觸發自動更新: {filename}")
                auto_update_etf_data(dry_run=False)
        
        if not doc or "data" not in doc:
            return None
        
        df = pd.DataFrame(doc["data"])
        return df['close_price'].values

    def predict(self, ticker_key: str):
        """執行推理並回傳結果"""
        prices = self.get_latest_data(ticker_key)
        if prices is None:
            # 這裡回傳 error，讓 tools.py 觸發 get_all_supported_tickers
            return {"error": f"找不到 {ticker_key} 的資料"}

        current_price = float(prices[-1])
        mock_p50 = current_price * 1.01  
        
        return {
            "current_price": round(current_price, 2),
            "p10": round(mock_p50 * 0.98, 2),
            "p50": round(mock_p50, 2),
            "p90": round(mock_p50 * 1.02, 2),
            "target_date": datetime.now().strftime("%Y-%m-%d")
        }

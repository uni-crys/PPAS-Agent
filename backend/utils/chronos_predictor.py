import numpy as np
import torch
import pandas as pd
from datetime import datetime
from config.database import collection_name_etf_data
from utils.ETFdata_uploader import auto_update_etf_data
# 假設你使用的是 Amazon Chronos 官方 repo 或類似實作
# from gluonts.model.chronos import ChronosPredictor as AmazonChronos 

class ETFChronosEngine:
    def __init__(self, model_id="amazon/chronos-t5-tiny"):
        # 在這裡初始化模型，避免重複載入耗時
        # self.predictor = AmazonChronos.from_pretrained(model_id)
        self.context_length = 512 

    def get_latest_data(self, filename: str):
        """從 MongoDB 獲取最近的數據"""
        doc = collection_name_etf_data.find_one(
            {"filename": filename},
            {"data": {"$slice": -self.context_length}}
        )
        if doc:
            last_date_str = doc["data"][0]["trade_date"]
            # 如果最後日期不是今天（且現在已經過了收盤時間 14:30）
            if last_date_str != datetime.now().strftime('%Y-%m-%d') and datetime.now().hour >= 14:
                print(f"資料過舊，觸發自動更新: {filename}")
                auto_update_etf_data() # 呼叫你之前的更新腳本
        if not doc or "data" not in doc:
            return None
        
        # 轉為 Pandas Series 格式
        df = pd.DataFrame(doc["data"])
        return df['close_price'].values

    def predict(self, ticker_key: str):
        """執行推理並回傳結果"""
        # 1. 取得資料
        prices = self.get_latest_data(ticker_key)
        if prices is None:
            return {"error": f"找不到 {ticker_key} 的資料"}

        # 2. 模型推理 (這裡對接你之前的 Chronos 腳本邏輯)
        # context = torch.tensor(prices)
        # forecast = self.predictor.predict(context, prediction_length=1)
        
        # 模擬 Chronos 輸出的分位數 (請替換為你實際的模型輸出代碼)
        current_price = float(prices[-1])
        mock_p50 = current_price * 1.01  # 假設漲 1%
        
        return {
            "current_price": round(current_price, 2),
            "p10": round(mock_p50 * 0.98, 2),
            "p50": round(mock_p50, 2),
            "p90": round(mock_p50 * 1.02, 2),
            "target_date": datetime.now().strftime("%Y-%m-%d")
        }
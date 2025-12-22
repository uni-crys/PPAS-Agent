import yfinance as yf
from datetime import datetime, timedelta
from config.database import collection_name_etf_data
import pandas as pd

# 配置資訊
target_etfs = {
    "0050": {"ticker": "0050.TW", "symbol_id": 50},
    "0052": {"ticker": "0052.TW", "symbol_id": 52},
    "0056": {"ticker": "0056.TW", "symbol_id": 56},
    "00632R": {"ticker": "00632R.TW", "symbol_id": "632R"},
    "00679B": {"ticker": "00679B.TWO", "symbol_id": "679B"},
    "00878": {"ticker": "00878.TW", "symbol_id": 878}
}

def auto_update_etf_data():
    """
    自動檢查並更新 MongoDB 中的 ETF 增量資料
    """
    print(f"Starting ETF automatic update: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    total_updated = 0

    for filename, info in target_etfs.items():
        try:
            # 1. 獲取最後日期
            doc = collection_name_etf_data.find_one(
                {"filename": filename},
                {"data": {"$slice": -1}}
            )

            if not doc or "data" not in doc or len(doc["data"]) == 0:
                print(f"Warning: {filename} not found in DB.")
                continue

            last_date_str = doc["data"][0]["trade_date"]
            start_date_obj = datetime.strptime(last_date_str, '%Y-%m-%d') + timedelta(days=1)
            start_date = start_date_obj.strftime('%Y-%m-%d')
            
            # 判斷是否需要更新
            if start_date_obj.date() >= datetime.now().date():
                print(f"Info: {filename} is already up to date.")
                continue

            # 2. 下載新資料
            # 使用 auto_adjust=True 以確保獲得與校正後 DB 一致的還原價
            df = yf.download(info['ticker'], start=start_date, auto_adjust=True)
            
            if df is None or df.empty:
                print(f"Info: No new market days for {filename}.")
                continue

            # 3. 格式化資料
            df = df.reset_index()
            new_entries = []
            
            for i in range(len(df)):
                raw_date = pd.to_datetime(df['Date'].iloc[i])
                
                # 確保數值型別為基本 Python float/int，避免 MongoDB 無法識別 numpy 型別
                entry = {
                    "trade_date": raw_date.strftime('%Y-%m-%d'),
                    "symbol_id": info['symbol_id'],
                    "open_price": round(float(df['Open'].iloc[i].item()), 2),
                    "high_price": round(float(df['High'].iloc[i].item()), 2),
                    "low_price": round(float(df['Low'].iloc[i].item()), 2),
                    "close_price": round(float(df['Close'].iloc[i].item()), 2),
                    "volume": int(df['Volume'].iloc[i].item()),
                    "ref_price": None,
                    "amt": None,
                    "next_up": None,
                    "next_dn": None,
                    "turn_over": None
                }
                new_entries.append(entry)

            # 4. 執行 MongoDB 更新 ($push)
            if new_entries:
                result = collection_name_etf_data.update_one(
                    {"filename": filename},
                    {"$push": {"data": {"$each": new_entries}}}
                )
                if result.modified_count > 0:
                    print(f"Successfully added {len(new_entries)} days to {filename} ({new_entries[0]['trade_date']} to {new_entries[-1]['trade_date']})")
                    total_updated += 1
            
        except Exception as e:
            print(f"Error updating {filename}: {str(e)}")

    print(f"Update finished. Total ETFs updated: {total_updated}")

if __name__ == "__main__":
    auto_update_etf_data()
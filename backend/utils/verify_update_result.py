from config.database import collection_name_etf_data
import pandas as pd

def final_check():
    print("=== ETF 自動更新工具執行結果驗證 ===")
    
    # 我們檢查 0050 (有分割) 和 0056 (無分割) 作為代表
    test_targets = ["0050", "0052", "0056"]
    
    for filename in test_targets:
        doc = collection_name_etf_data.find_one({"filename": filename}, {"data": {"$slice": -5}})
        if not doc:
            print(f"Error: 找不到 {filename} 的資料")
            continue
            
        data = doc["data"]
        df = pd.DataFrame(data)
        
        print(f"\n[檢查標的: {filename}]")
        print(df[['trade_date', 'close_price', 'volume']].to_string(index=False))
        
        # 驗證 1: 日期是否更新到最新 (預期應包含 2025-12-17)
        latest_date = df['trade_date'].iloc[-1]
        print(f"-> 最新日期: {latest_date}")
        
        # 驗證 2: 價格量級是否正確
        latest_price = df['close_price'].iloc[-1]
        if filename == "0050":
            if 55 <= latest_price <= 70:
                print("✅ 0050 價格正確 (處於 60 左右的還原價量級)")
            else:
                print(f"❌ 0050 價格異常: {latest_price} (預期應在 60 附近)")
        
        elif filename == "0052":
            if 30 <= latest_price <= 45:
                print("✅ 0052 價格正確 (處於 35 左右的還原價量級)")
            else:
                print(f"❌ 0052 價格異常: {latest_price} (預期應在 35 附近)")

        elif filename == "0056":
            if 30 <= latest_price <= 45:
                print("✅ 0056 價格正確 (維持原始量級)")
            else:
                print(f"❌ 0056 價格異常: {latest_price}")

if __name__ == "__main__":
    final_check()
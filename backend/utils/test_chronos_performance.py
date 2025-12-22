import sys
import os

# --- 1. 核心路徑修正：必須放在所有自定義 import 之前 ---
# 取得目前檔案的絕對路徑
current_file = os.path.abspath(__file__)
# 取得 backend 根目錄 (假設檔案在 backend/utils/ 裡)
backend_root = os.path.dirname(os.path.dirname(current_file))

if backend_root not in sys.path:
    # 使用 insert(0) 確保優先搜尋根目錄
    sys.path.insert(0, backend_root)

# --- 2. 現在進行 import ---
import torch
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from chronos import ChronosPipeline
from sklearn.metrics import mean_absolute_error

# 嘗試匯入資料庫設定
try:
    from config.database import collection_name_etf_data
    print("Successfully connected to MongoDB configuration.")
except ImportError as e:
    print(f"Import Error: {e}")
    print(f"Current sys.path: {sys.path}")
    sys.exit(1)

def test_chronos_accuracy(filename="0050"):
    # 載入 Chronos 模型 (模型已下載，這次會很快)
    print(f"\n--- Running Chronos-Base for {filename} ---")
    pipeline = ChronosPipeline.from_pretrained(
        "amazon/chronos-t5-base",
        device_map="auto", 
        torch_dtype=torch.bfloat16,
    )

    # 2. 從 MongoDB 準備數據
    doc = collection_name_etf_data.find_one({"filename": filename})
    if not doc:
        print(f"Error: No data found for {filename} in etf_data_collection.")
        return

    # 提取收盤價
    prices = [d["close_price"] for d in doc["data"]]
    df = pd.Series(prices)
    
    test_size = int(len(df) * 0.1)
    train_data = df[:-test_size]
    test_data = df[-test_size:].values
    
    print(f"Testing on last {test_size} days...")

    predictions = []
    history = list(train_data)

    # 執行滾動預測
    with torch.no_grad():
        for i in range(test_size):
            # 限制 Context 長度為 512
            context = torch.tensor(history[-512:])
            
            # 預測未來 1 步
            forecast = pipeline.predict(context, prediction_length=1)
            
            # 取中位數
            pred_value = np.median(forecast[0].numpy())
            predictions.append(pred_value)
            
            # 更新歷史紀錄供下一次預測使用
            history.append(test_data[i])
            
            if (i + 1) % 10 == 0:
                print(f"Progress: {i+1}/{test_size} days predicted...")

    predictions = np.array(predictions)

    # 4. 指標計算
    mae = mean_absolute_error(test_data, predictions)
    mape = np.mean(np.abs((test_data - predictions) / test_data)) * 100
    
    # 方向準確率 (Directional Accuracy)
    actual_last_day = train_data.iloc[-1]
    all_actual = np.concatenate([[actual_last_day], test_data])
    true_diff = np.diff(all_actual)
    
    all_prev_actual = np.concatenate([[actual_last_day], test_data[:-1]])
    pred_diff = predictions - all_prev_actual
    
    dir_acc = np.sum((true_diff > 0) == (pred_diff > 0)) / len(true_diff) * 100

    print(f"\n--- Chronos 性能報告 ({filename}) ---")
    print(f"平均絕對誤差 (MAE): {mae:.2f} 元")
    print(f"平均百分比誤差 (MAPE): {mape:.2f}%")
    print(f"方向準確率 (Directional Accuracy): {dir_acc:.2f}%")

    # 5. 繪圖並儲存
    plt.figure(figsize=(12, 6))
    plt.plot(test_data, label='Actual Price', color='blue', alpha=0.7)
    plt.plot(predictions, label='Chronos Prediction', color='green', linestyle='--')
    plt.title(f"{filename} Chronos Zero-shot Verification")
    plt.legend()
    plt.grid(True)
    plt.savefig(f"chronos_check_{filename}.png")
    plt.close()
    print(f"Result plot saved to: chronos_check_{filename}.png")

if __name__ == "__main__":
    test_chronos_accuracy("0050")
    test_chronos_accuracy("0052")
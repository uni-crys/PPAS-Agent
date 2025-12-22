import torch
import numpy as np
import joblib
import matplotlib.pyplot as plt
from config.database import collection_name_etf_data
from models.transformer_model import ETFTransformer
from sklearn.metrics import mean_absolute_error

def verify_accuracy(filename="0050"):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    window_size = 14
    
    # 1. 載入模型與 Scaler
    scaler_path = f"models/scaler_{filename}.joblib"
    model_path = f"models/transformer_{filename}.pth"
    
    scaler = joblib.load(scaler_path)
    
    # 【關鍵修正】：這裡必須指定 input_dim=6，與訓練時保持一致
    model = ETFTransformer(input_dim=6).to(device) 
    model.load_state_dict(torch.load(model_path, map_location=device))
    model.eval()

    # 2. 從 MongoDB 準備數據
    doc = collection_name_etf_data.find_one({"filename": filename})
    
    # 【關鍵修正】：這裡也要加入第 6 個特徵 (Amplitude)，否則 Scaler 會報錯
    raw_data = []
    for d in doc["data"]:
        amplitude = d["high_price"] - d["low_price"]
        raw_data.append([
            d["open_price"], 
            d["high_price"], 
            d["low_price"], 
            d["close_price"], 
            d["volume"],
            amplitude
        ])
        
    features = np.array(raw_data)
    scaled_features = scaler.transform(features)

    X, y_true_scaled = [], []
    for i in range(len(scaled_features) - window_size):
        X.append(scaled_features[i:i + window_size])
        y_true_scaled.append(scaled_features[i + window_size, 3])
    
    test_size = int(len(X) * 0.1)
    X_test = torch.tensor(np.array(X[-test_size:]), dtype=torch.float32).to(device)
    y_true_scaled = np.array(y_true_scaled[-test_size:])

    # 3. 執行預測
    with torch.no_grad():
        y_pred_scaled = model(X_test).cpu().numpy().flatten()

    # 4. 逆轉標準化 (還原回真實價格)
    def inverse_scale(scaled_val):
        # 建立一個符合 6 特徵維度的假矩陣
        dummy = np.zeros((len(scaled_val), 6))
        dummy[:, 3] = scaled_val
        return scaler.inverse_transform(dummy)[:, 3]

    y_true_real = inverse_scale(y_true_scaled)
    y_pred_real = inverse_scale(y_pred_scaled)

    # 5. 計算指標
    mae = mean_absolute_error(y_true_real, y_pred_real)
    mape = np.mean(np.abs((y_true_real - y_pred_real) / y_true_real)) * 100
    dir_acc = calculate_direction_accuracy(y_true_real, y_pred_real)
    
    print(f"\n--- {filename} 性能報告 (優化版) ---")
    print(f"平均絕對誤差 (MAE): {mae:.2f} 元")
    print(f"平均百分比誤差 (MAPE): {mape:.2f}%")
    print(f"方向準確率 (Directional Accuracy): {dir_acc:.2f}%")

    # 6. 繪圖
    plt.figure(figsize=(12, 6))
    plt.plot(y_true_real, label='Actual Price', color='blue', alpha=0.7)
    plt.plot(y_pred_real, label='Predicted Price', color='red', linestyle='--')
    plt.title(f"{filename} Optimized Model Verification")
    plt.legend()
    plt.grid(True)
    plt.savefig(f"accuracy_check_{filename}_v2.png")

def calculate_direction_accuracy(true, pred):
    true_diff = np.diff(true)
    pred_diff = np.diff(pred)
    correct_direction = np.sum((true_diff > 0) == (pred_diff > 0))
    return (correct_direction / len(true_diff)) * 100

if __name__ == "__main__":
    for target in ["0050", "0052"]:
        verify_accuracy(target)
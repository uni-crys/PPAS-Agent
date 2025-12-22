import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset
import numpy as np
import joblib
import os
from sklearn.preprocessing import StandardScaler
from config.database import collection_name_etf_data
from models.transformer_model import ETFTransformer

# 1. Dataset class definition
class ETFDataset(Dataset):
    def __init__(self, sequences, labels):
        self.sequences = torch.tensor(sequences, dtype=torch.float32)
        self.labels = torch.tensor(labels, dtype=torch.float32)
    def __len__(self):
        return len(self.sequences)
    def __getitem__(self, idx):
        return self.sequences[idx], self.labels[idx]

# 2. Data preparation function with Enhanced Features
def prepare_data(filename, window_size=14):
    print(f"--- Fetching data for {filename} from MongoDB ---")
    doc = collection_name_etf_data.find_one({"filename": filename})
    if not doc or "data" not in doc: 
        print(f"Warning: No data found for {filename}. Skipping.")
        return None, None

    # Enhanced Features: Open, High, Low, Close, Volume, Amplitude(High-Low)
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
    
    # Initialize and fit scaler
    scaler = StandardScaler()
    scaled_features = scaler.fit_transform(features)
    
    # Save scaler for inference
    scaler_path = f"models/scaler_{filename}.joblib"
    joblib.dump(scaler, scaler_path)
    
    X, y = [], []
    for i in range(len(scaled_features) - window_size):
        X.append(scaled_features[i:i + window_size])
        # Predict next day close_price (Index 3 is Close)
        y.append(scaled_features[i + window_size, 3]) 
        
    return np.array(X), np.array(y).reshape(-1, 1)

# 3. Optimized training function
def train_single_etf(filename):
    WINDOW_SIZE = 14
    EPOCHS = 200 # Increased epochs for better convergence
    BATCH_SIZE = 32
    LEARNING_RATE = 0.001
    DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    X, y = prepare_data(filename, WINDOW_SIZE)
    if X is None: return

    # Train/Test split (90% for training)
    split = int(len(X) * 0.9)
    train_loader = DataLoader(ETFDataset(X[:split], y[:split]), batch_size=BATCH_SIZE, shuffle=True)

    # Initialize model with 6 input dimensions
    model = ETFTransformer(input_dim=6).to(DEVICE)
    criterion = nn.MSELoss()
    
    # Optimizer with Weight Decay to prevent overfitting
    optimizer = optim.Adam(model.parameters(), lr=LEARNING_RATE, weight_decay=1e-5)
    
    # Learning Rate Scheduler: Reduce LR when loss plateaus
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode='min', factor=0.5, patience=10, verbose=True
    )

    print(f"Starting optimized training for {filename}...")
    for epoch in range(EPOCHS):
        model.train()
        total_loss = 0
        for batch_X, batch_y in train_loader:
            batch_X, batch_y = batch_X.to(DEVICE), batch_y.to(DEVICE)
            optimizer.zero_grad()
            pred = model(batch_X)
            loss = criterion(pred, batch_y)
            loss.backward()
            optimizer.step()
            total_loss += loss.item()
        
        avg_loss = total_loss / len(train_loader)
        
        # Step the scheduler based on average loss
        scheduler.step(avg_loss)
        
        if (epoch + 1) % 50 == 0:
            print(f"Epoch [{epoch+1}/{EPOCHS}] Average Loss for {filename}: {avg_loss:.6f}")

    # Save model weights
    model_path = f"models/transformer_{filename}.pth"
    torch.save(model.state_dict(), model_path)
    print(f"Model saved: {model_path}\n")

# 4. Main execution
if __name__ == "__main__":
    if not os.path.exists("models"):
        os.makedirs("models")
    
    all_etfs = ["0050", "0052", "0056", "00632R", "00679B", "00878"]
    
    print(f"Initializing batch training with optimized parameters for {len(all_etfs)} ETFs...")
    for etf in all_etfs:
        train_single_etf(etf)
    print("Batch training sequence completed successfully.")
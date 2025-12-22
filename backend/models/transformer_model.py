import torch
import torch.nn as nn
import math

class PositionalEncoding(nn.Module):
    def __init__(self, d_model, max_len=5000):
        super(PositionalEncoding, self).__init__()
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model))
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        pe = pe.unsqueeze(0)
        self.register_buffer('pe', pe)

    def forward(self, x):
        return x + self.pe[:, :x.size(1), :]

class ETFTransformer(nn.Module):
    def __init__(self, input_dim=6, d_model=128, nhead=8, num_layers=4, dim_feedforward=256, dropout=0.1):
        """
        input_dim: 特徵數量 
        d_model: 投影後的維度
        nhead: 注意力機制頭數
        num_layers: Transformer 層數
        """
        super(ETFTransformer, self).__init__()
        
        # 特徵投影層：將 5 個特徵轉為 d_model 維度
        self.feature_projection = nn.Linear(input_dim, d_model)
        
        # 位置編碼層
        self.pos_encoder = PositionalEncoding(d_model)
        
        # Transformer Encoder 層
        encoder_layers = nn.TransformerEncoderLayer(
            d_model=d_model, 
            nhead=nhead, 
            dim_feedforward=dim_feedforward, 
            dropout=dropout,
            batch_first=True
        )
        self.transformer_encoder = nn.TransformerEncoder(encoder_layers, num_layers=num_layers)

        # 增加一個隱藏層，平滑預測輸出
        self.fc = nn.Sequential(
            nn.Linear(d_model, 64),
            nn.ReLU(),
            nn.Linear(64, 1)
        )
        

    def forward(self, src):
        # src shape: [batch_size, seq_len, input_dim] -> [batch, 14, 5]
        
        # 投影特徵
        x = self.feature_projection(src) # [batch, 14, 64]
        
        # 加入位置編碼
        x = self.pos_encoder(x)
        
        # 進入 Transformer
        output = self.transformer_encoder(x) # [batch, 14, 64]
        
        # 取最後一個時間點的輸出作為預測基礎
        last_time_step = output[:, -1, :] # [batch, 64]
        
        # 最終線性層
        prediction = self.fc(last_time_step)
        return prediction

# 測試代碼：驗證維度是否正確
if __name__ == "__main__":
    model = ETFTransformer()
    # 模擬 14 天的資料輸入，Batch Size 為 32
    example_input = torch.randn(32, 14, 5) 
    output = model(example_input)
    print(f"輸入維度: {example_input.shape}")
    print(f"預測輸出維度: {output.shape}") # 應該是 [32, 1]
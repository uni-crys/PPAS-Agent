# 使用 Python 3.11 基礎映象 
FROM python:3.11-slim

# 設定環境變數：確保 Log 即時輸出（對論文紀錄思考鏈至關重要）
# 這與在 docker-compose 設定 PYTHONUNBUFFERED=1 效果相同
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# 安裝編譯所需的系統依賴 
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 設定容器內的工作目錄
WORKDIR /app

# 複製 requirements 並安裝
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 複製後端所有檔案到容器內的 /app
COPY . .

# 修正權限（防止遷移資料夾後可能發生的執行權限問題）
RUN chmod -R 755 /app

# 暴露端口 
EXPOSE 8000

# 啟動命令 
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
# PPAS Agent

PPAS（Price Prediction as a Service）是一套可操作的 ETF 股價預測平台，整合資料更新、模型訓練、評估、部署、推論與 AI 對話功能。

目前支援四種真正的模型 trainer：

- Linear Regression（scikit-learn）
- ARIMA（statsmodels）
- 2-Layer Neural Network（scikit-learn MLPRegressor）
- Transformer（PyTorch）

前端可設定股票、資料期間與超參數；後端會將訓練任務送入 Redis/RQ
持久化佇列，由獨立 worker 執行。任務狀態、模型、指標與預測結果保存於
MongoDB，模型 artifact 保存於 Docker volume。

> 本專案提供模型研究與系統原型，不構成任何投資建議。

## 功能

- 使用者註冊與登入
- LR、ARIMA、NN、Transformer 模型訓練
- MongoDB 持久化訓練任務、模型與預測紀錄
- 訓練進度追蹤與失敗任務重試
- 實際股價與預測股價折線圖
- 方向準確率、MAPE、MAE、MSE 與 Loss 指標
- 模型部署、下架與刪除
- 最多比較四個已部署模型的預測結果
- Yahoo Finance ETF 行情增量更新
- 台北時間平日 14:30 自動檢查行情
- 訓練與預測前自動檢查資料新鮮度
- PPAS AI Agent 對話介面
- Docker Compose 一鍵啟動

## 系統架構

```mermaid
flowchart LR
    UI["React UI"] -->|"/api"| Nginx["Nginx :80"]
    Nginx --> API["FastAPI :8000"]
    API --> Queue["Redis / RQ queue"]
    Queue --> Worker["Training worker"]
    Worker --> LR["Linear Regression"]
    Worker --> AR["ARIMA"]
    Worker --> NN["Neural Network"]
    Worker --> TR["Transformer"]
    API --> Mongo["MongoDB Atlas / Local MongoDB"]
    Worker --> Mongo
    Worker --> Artifacts["Model artifact volume"]
    API --> Yahoo["Yahoo Finance"]
    API --> Agent["PPAS Agent"]
```

### 模型生命週期

```text
選擇模型與參數
    → 建立 Training Job
    → 後端訓練與驗證
    → 查看模型評估
    → 部署模型
    → 預測股價
```

完成的訓練任務會從「訓練進度」移除，模型與完整評估結果會保留在「模型管理 → 詳情」。

## 技術棧

| 區域 | 技術 |
|---|---|
| Frontend | React 18、React Router、React Bootstrap、Vite |
| Reverse proxy | Nginx |
| Backend | FastAPI、Uvicorn、Python 3.11 |
| Database | MongoDB / MongoDB Atlas |
| ML | scikit-learn、statsmodels、PyTorch |
| Market data | pandas、yfinance |
| Agent | LangChain、Google Generative AI |
| Job queue | Redis 7、RQ worker |
| Runtime | Docker Compose |

## 專案目錄

```text
PPAS-Agent/
├── backend/
│   ├── agents/                  # PPAS Agent 與工具
│   ├── config/                  # MongoDB 連線設定
│   ├── models/                  # PyTorch 模型定義
│   ├── routes/
│   │   ├── ml_route.py          # 訓練、模型、部署、推論 API
│   │   ├── agent_route.py       # Agent API
│   │   └── route.py             # 登入與舊版相容 API
│   ├── services/
│   │   ├── training.py          # 四種 trainer 與推論流程
│   │   └── market_data.py       # 資料新鮮度與 14:30 排程
│   ├── utils/
│   │   └── ETFdata_uploader.py  # ETF 增量更新、驗證與備份
│   └── main.py
├── src/
│   ├── components/              # 共用圖表元件
│   ├── Styles/
│   ├── UI/
│   └── utils/api.js             # 統一前端 API client
├── docker-compose.yml
├── Dockerfile.frontend
└── nginx.conf
```

## 快速開始

### 必要環境

- Docker Desktop
- MongoDB Atlas project，或使用 Compose 提供的本機 MongoDB
- Atlas 必須已有 `etf_data_collection` 才能執行模型訓練
- 若要使用 PPAS Agent，需要 Google API key

### 1. 建立環境設定

```bash
cp .env.example .env
```

MongoDB Atlas 範例：

```dotenv
MONGO_URI=mongodb+srv://<username>:<password>@<cluster-host>/?retryWrites=true&w=majority
MONGO_DB_NAME=users_db
GOOGLE_API_KEY=<optional-google-api-key>
VITE_API_BASE_URL=
```

注意：

- 請勿將 `.env` 提交至 Git。
- Atlas 帳號需要對 `users_db` 具備讀寫權限。
- Atlas Network Access 必須允許目前電腦或部署環境的 IP。
- 密碼若包含特殊字元，必須先進行 URL encoding。

若不設定 Atlas URI，Compose 預設會連線至本機 MongoDB：

```text
mongodb://your_admin_user:your_strong_password@mongodb:27017/?authSource=admin
```

本機 MongoDB 初始不含 ETF 資料，因此只能啟動系統，無法直接訓練模型。

### 2. 啟動服務

```bash
docker compose up -d --build
```

### 3. 開啟系統

| 服務 | URL |
|---|---|
| PPAS 前端 | http://localhost |
| FastAPI | http://localhost:8000 |
| Swagger API 文件 | http://localhost:8000/docs |
| Liveness | http://localhost:8000/health |
| Readiness | http://localhost:8000/ready |
| 本機 MongoDB | mongodb://localhost:27017 |

查看容器：

```bash
docker compose ps
```

查看 API 與 worker 結構化 JSON 日誌：

```bash
docker compose logs -f backend-api worker
```

停止服務：

```bash
docker compose down
```

不要使用 `docker compose down -v`，除非確定要刪除本機 MongoDB 與模型 artifact volume。

## 前端操作流程

1. 建立帳號並登入。
2. 在「模型訓練」選擇模型、股票、資料期間與超參數。
3. 送出後進入「訓練進度」查看等待中或執行中的任務。
4. 任務完成後前往「模型管理」。
5. 點擊模型的「詳情」查看驗證圖表與指標。
6. 將模型部署為 Online。
7. 前往「股價預測」選擇已部署模型與未來日期。

## 模型設計

### 訓練資料

目前使用最近 14 個交易日建立時間序列輸入，特徵包含：

- 開盤價變化
- 最高價變化
- 最低價變化
- 收盤價變化
- 成交量變化
- 當日振幅

資料採時間順序切分：

```text
前 80%：訓練集
後 20%：驗證集
```

### 預測目標

新版模型在內部預測下一交易日的對數報酬率：

```text
預測股價 = 最新股價 × exp(預測對數報酬率)
```

API 與前端輸出仍然是股價。這種設計可降低股票分割與不同價格尺度對模型的影響。

推論預設限制每日報酬率在 ±10% 內，可透過 `daily_return_cap` 調整，但後端最高限制為 30%。

### 評估指標

| 指標 | 說明 |
|---|---|
| 方向準確率 | 預測漲跌方向與實際方向一致的比例 |
| MAPE | 平均絕對百分比誤差 |
| MAE | 平均絕對價格誤差 |
| MSE | 均方誤差 |
| Loss history | 模型訓練期間的 loss 趨勢 |

「方向準確率」不是預測正確的機率，也不是統計信賴區間。

### Artifact 格式

| 模型 | 格式 |
|---|---|
| LR | `.joblib` |
| ARIMA | `.joblib` |
| NN | `.joblib` |
| Transformer | `.pt` |

Artifact 保存於容器的 `/app/artifacts`，並掛載至 `model_artifacts` named volume。

## ETF 資料

預設支援：

- 0050
- 0052
- 0056
- 00632R
- 00679B
- 00878

Atlas 的 `etf_data_collection` 文件格式：

```json
{
  "filename": "0050",
  "data": [
    {
      "trade_date": "2026-07-29",
      "open_price": 94.0,
      "high_price": 95.0,
      "low_price": 93.0,
      "close_price": 93.7,
      "volume": 12345678
    }
  ]
}
```

### 自動更新規則

- 使用 `Asia/Taipei` 時區。
- 平日 14:30 執行一次自動檢查。
- 週末不執行。
- 平日休市最多嘗試一次，結果會記錄於 `market_data_update_runs`。
- 後端在平日 14:30 後啟動時會補做當日檢查。
- 建立模型訓練與執行預測前都會檢查資料日期。
- 使用 MongoDB 執行紀錄與程序鎖避免同一天重複或併發更新。

更新程式使用 Yahoo Finance raw OHLCV（`auto_adjust=False`），只新增較新的交易日，不重寫既有清洗資料。正式更新前會：

1. 下載包含重疊日期的資料。
2. 驗證價格尺度。
3. 排除重複日期。
4. 將原始 MongoDB 文件備份至 `etf_data_backups`。
5. 使用 optimistic concurrency 寫入。

手動預覽，不寫入：

```bash
docker compose exec backend-api python utils/ETFdata_uploader.py
```

正式更新：

```bash
docker compose exec backend-api python utils/ETFdata_uploader.py --apply
```

## MongoDB collections

| Collection | 用途 |
|---|---|
| `user_collection` | 使用者資料 |
| `etf_data_collection` | ETF 歷史行情 |
| `training_jobs` | 訓練任務與進度 |
| `trained_models` | 模型設定、指標與部署狀態 |
| `predictions` | 預測歷史 |
| `etf_data_backups` | 行情更新前備份 |
| `market_data_update_runs` | 每日自動更新執行紀錄 |
| `chat_histories` | Agent 對話歷史 |

## ML lifecycle API

所有新版 ML API 以 `/api` 為前綴。

| Method | Path | 說明 |
|---|---|---|
| GET | `/api/catalog` | 支援模型與股票 |
| POST | `/api/training-jobs` | 建立訓練任務 |
| GET | `/api/training-jobs` | 查詢訓練任務 |
| GET | `/api/training-jobs/{job_id}` | 查詢單一任務 |
| POST | `/api/training-jobs/{job_id}/retry` | 重試失敗任務 |
| GET | `/api/models` | 查詢模型 |
| POST | `/api/models/{model_id}/deploy` | 部署模型 |
| POST | `/api/models/{model_id}/undeploy` | 下架模型 |
| DELETE | `/api/models/{model_id}` | 刪除離線模型 |
| POST | `/api/predictions` | 執行股價預測 |
| GET | `/api/predictions` | 查詢預測歷史 |
| POST | `/api/agent/chat` | PPAS Agent 對話 |

完整 request/response schema 請查看 Swagger：

```text
http://localhost:8000/docs
```

## 開發模式

### Frontend

```bash
npm install
npm start
```

開發伺服器：

```text
http://localhost:3000
```

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

`backend/requirements.in` 是人工維護的直接 dependency 清單；
`backend/requirements.txt` 是 Python 3.11 上由 `pip-compile` 產生的完整 pinned
lock。調整直接 dependency 後，請重新產生 lock：

```bash
cd backend
python -m piptools compile requirements.in \
  --output-file requirements.txt \
  --strip-extras \
  --extra-index-url https://download.pytorch.org/whl/cpu
```

Backend Dockerfile 使用 multi-stage wheel build；編譯工具只存在 builder，
不會進入 runtime image。第一次建置仍需下載 Torch CPU 與完整 wheels，之後只要
`requirements.txt` 未變，Docker 會重用 dependency layer。

另開終端啟動 Redis 與 worker：

```bash
docker compose up -d mongodb redis
cd backend
python worker.py
```

RQ 適合目前單一 Python 訓練 queue：相較 Celery，它不需要額外 result backend
與複雜 routing 設定；相較引入更多應用框架，維護範圍較小。Redis AOF 保存等待中
工作，RQ 保存 retry 與 timeout 狀態，MongoDB 則是 UI 查詢的業務狀態來源。
預設每次訓練逾時 3600 秒，失敗自動重試 2 次（10、30 秒退避），都可由
`.env` 調整。手動重試仍使用既有 API。

`/health` 只確認 API process 存活；`/ready` 會 ping MongoDB 與 Redis，任一
不可用便回傳 HTTP 503。每個 HTTP response 都包含 `X-Request-ID`，API 與
worker log 分別帶 request ID / job ID。請勿把 request body、Authorization
header 或使用者文件寫入 log。

## CI

`.github/workflows/ci.yml` 會在 push 與 pull request 執行：

- Python compile/import、後端單元測試（安裝完整 pinned `requirements.txt`）
- React test、critical dependency audit 與 Vite production build
- Docker Compose config 驗證與前後端 image build

pip、npm 與 BuildKit layer 均有快取；同一 branch 的舊執行會由 concurrency
cancellation 取消。

## 故障排查

- `/health` 正常但 `/ready` 為 503：查看 response 的 `checks`，再執行
  `docker compose ps` 與 `docker compose logs mongodb redis`。
- 任務長時間 `queued`：確認 `worker` healthy/running，並查看
  `docker compose logs worker`。worker 重啟後 Redis 內等待工作會繼續執行。
- 任務為 `retrying`：前一次嘗試失敗，RQ 正等待退避；最後一次失敗或逾時會
  寫成 `failed`，可經 `/api/training-jobs/{job_id}/retry` 手動重送。
- artifact 找不到：確認 API 與 worker 都掛載同一 `model_artifacts` volume。
- Redis volume 遺失會失去尚未執行的 queue payload；MongoDB job 記錄仍在，
  但需要人工確認後透過 retry API 重送，避免不確定狀態重複訓練。

### 驗證

Frontend production build：

```bash
docker compose build web
```

Backend Python syntax：

```bash
docker compose exec backend-api \
  python -m py_compile \
  services/training.py \
  services/market_data.py \
  routes/ml_route.py \
  utils/ETFdata_uploader.py
```

## 已知限制

- Agent 的 Chronos 工具目前是固定比例的 mock prediction，不是真正的
  Chronos 模型推論，也不等同於四種正式 trainer。
- 方向準確率不是預測機率；目前尚未提供統計預測區間。
- 平日休市判斷採「當日只檢查一次」策略，尚未直接串接 TWSE 交易日曆。
- 多步預測會遞迴使用前一步輸出，預測期間越長，不確定性越高。
- React Router 目前公開版本仍有只影響 SSR/RSC/action server 路徑的 security
  advisory；PPAS 是 client-only SPA，仍應在上游發布修正版後優先升級。
- 舊版相容 API 仍保留於 `backend/routes/route.py`，新功能應優先使用 `/api` ML lifecycle API。

## 安全注意事項

- 不要在程式碼、README、Docker image 或 Git commit 中放入 Atlas URI、密碼或 API key。
- 正式環境應限制 CORS、MongoDB Network Access 與資料庫帳號權限。
- 正式部署不應使用 Uvicorn `--reload`。
- 模型預測結果僅供研究，不應直接作為投資決策。

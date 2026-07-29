import math
import os
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

import joblib
import numpy as np
import torch
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from statsmodels.tsa.arima.model import ARIMA
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from models.transformer_model import ETFTransformer


ProgressCallback = Callable[[int], None]
FEATURE_NAMES = [
    "open_price",
    "high_price",
    "low_price",
    "close_price",
    "volume",
]
WINDOW_SIZE = 14
DEFAULT_DAILY_RETURN_CAP = 0.10
SPLIT_RATIO_THRESHOLD = 0.35
ARTIFACT_ROOT = Path(
    os.getenv(
        "MODEL_ARTIFACT_DIR",
        str(Path(__file__).resolve().parents[1] / "artifacts"),
    )
)


def prepare_market_data(
    rows: List[Dict[str, Any]],
) -> Tuple[np.ndarray, np.ndarray, List[Dict[str, Any]]]:
    raw = []
    for row in rows:
        values = [float(row[name]) for name in FEATURE_NAMES]
        raw.append(values)
    market = np.asarray(raw, dtype=np.float64)
    if len(market) < 50:
        raise ValueError("訓練資料至少需要 50 個交易日")
    if not np.isfinite(market).all() or np.any(market[:, :4] <= 0):
        raise ValueError("訓練資料包含無效數值")

    adjusted = market.copy()
    split_events = []
    # Atlas 保留原始行情；只在訓練副本中將分割前價格換算至分割後尺度。
    for index in range(1, len(adjusted)):
        ratio = adjusted[index, 3] / adjusted[index - 1, 3]
        if ratio < (1 - SPLIT_RATIO_THRESHOLD) or ratio > (
            1 + SPLIT_RATIO_THRESHOLD
        ):
            adjusted[:index, :4] *= ratio
            split_events.append(
                {
                    "index": index,
                    "price_scale_ratio": round(float(ratio), 6),
                }
            )

    prices = adjusted[:, 3].copy()
    previous_close = np.concatenate(([prices[0]], prices[:-1]))
    previous_volume = np.concatenate(([adjusted[0, 4]], adjusted[:-1, 4]))
    safe_volume = np.maximum(adjusted[:, 4], 1.0)
    safe_previous_volume = np.maximum(previous_volume, 1.0)
    features = np.column_stack(
        [
            np.log(adjusted[:, 0] / previous_close),
            np.log(adjusted[:, 1] / previous_close),
            np.log(adjusted[:, 2] / previous_close),
            np.log(prices / previous_close),
            np.log(safe_volume / safe_previous_volume),
            (adjusted[:, 1] - adjusted[:, 2]) / previous_close,
        ]
    )
    features[0] = 0.0
    return features, prices, split_events


def make_sequences(
    features: np.ndarray, window_size: int = WINDOW_SIZE
) -> Tuple[np.ndarray, np.ndarray]:
    x, y = [], []
    for index in range(len(features) - window_size):
        x.append(features[index : index + window_size])
        y.append(features[index + window_size, 3])
    return np.asarray(x), np.asarray(y)


def metric_payload(
    actual: np.ndarray, predicted: np.ndarray, previous: np.ndarray
) -> Dict[str, Any]:
    actual = np.asarray(actual, dtype=float).reshape(-1)
    predicted = np.asarray(predicted, dtype=float).reshape(-1)
    previous = np.asarray(previous, dtype=float).reshape(-1)
    mse = float(mean_squared_error(actual, predicted))
    mae = float(mean_absolute_error(actual, predicted))
    safe_actual = np.where(np.abs(actual) < 1e-8, 1e-8, actual)
    mape = float(np.mean(np.abs((actual - predicted) / safe_actual)) * 100)
    actual_direction = actual >= previous
    predicted_direction = predicted >= previous
    directional_accuracy = float(np.mean(actual_direction == predicted_direction))
    return {
        "accuracy": round(directional_accuracy, 4),
        "directional_accuracy": round(directional_accuracy * 100, 2),
        "mse": round(mse, 6),
        "mae": round(mae, 4),
        "mape": round(mape, 2),
        "actual": [round(value, 4) for value in actual[-30:]],
        "predicted": [round(value, 4) for value in predicted[-30:]],
    }


def split_sequences(x: np.ndarray, y: np.ndarray):
    split = max(1, min(len(x) - 1, int(len(x) * 0.8)))
    return x[:split], x[split:], y[:split], y[split:]


def train_sklearn(
    model_type: str,
    features: np.ndarray,
    prices: np.ndarray,
    hyperparameters: Dict[str, Any],
    artifact_path: Path,
    progress: ProgressCallback,
) -> Dict[str, Any]:
    x, y = make_sequences(features)
    x_train, x_test, y_train, y_test = split_sequences(x, y)
    x_train = x_train.reshape(len(x_train), -1)
    x_test = x_test.reshape(len(x_test), -1)
    x_scaler = StandardScaler().fit(x_train)
    y_scaler = StandardScaler().fit(y_train.reshape(-1, 1))
    progress(28)

    if model_type == "LR":
        estimator = LinearRegression()
    else:
        hidden = int(hyperparameters.get("hidden_dim", 64))
        hidden = max(8, min(hidden, 512))
        epochs = int(hyperparameters.get("num_epochs", 50))
        epochs = max(10, min(epochs, 500))
        learning_rate = float(hyperparameters.get("learning_rate", 0.001))
        activation = str(hyperparameters.get("activation_function", "ReLU")).lower()
        activation = activation if activation in {"identity", "logistic", "tanh", "relu"} else "relu"
        estimator = MLPRegressor(
            hidden_layer_sizes=(hidden, max(4, hidden // 2)),
            activation=activation,
            learning_rate_init=learning_rate,
            max_iter=epochs,
            random_state=42,
            early_stopping=True,
            validation_fraction=0.15,
        )

    estimator.fit(
        x_scaler.transform(x_train),
        y_scaler.transform(y_train.reshape(-1, 1)).ravel(),
    )
    progress(72)
    predicted_scaled = estimator.predict(x_scaler.transform(x_test))
    predicted_returns = y_scaler.inverse_transform(
        predicted_scaled.reshape(-1, 1)
    ).ravel()
    cap = max(
        0.01,
        min(float(hyperparameters.get("daily_return_cap", DEFAULT_DAILY_RETURN_CAP)), 0.3),
    )
    predicted_returns = np.clip(predicted_returns, -cap, cap)
    split_at = len(x_train)
    previous = prices[WINDOW_SIZE - 1 + split_at : -1]
    actual = prices[WINDOW_SIZE + split_at :]
    predicted = previous * np.exp(predicted_returns)
    metrics = metric_payload(actual, predicted, previous)
    metrics["loss_history"] = [
        round(float(value), 6)
        for value in getattr(estimator, "loss_curve_", [metrics["mse"]])[-30:]
    ]
    metrics["accuracy_history"] = [metrics["accuracy"]]
    joblib.dump(
        {
            "kind": model_type,
            "estimator": estimator,
            "x_scaler": x_scaler,
            "y_scaler": y_scaler,
            "window_size": WINDOW_SIZE,
            "last_features": features[-WINDOW_SIZE:],
            "last_price": float(prices[-1]),
            "daily_return_cap": cap,
            "target": "next_day_log_return",
        },
        artifact_path,
    )
    return metrics


def train_arima(
    features: np.ndarray,
    prices: np.ndarray,
    hyperparameters: Dict[str, Any],
    artifact_path: Path,
    progress: ProgressCallback,
) -> Dict[str, Any]:
    returns = features[1:, 3]
    split = max(30, min(len(returns) - 5, int(len(returns) * 0.8)))
    train, test = returns[:split], returns[split:]
    order = (
        max(0, min(int(hyperparameters.get("p", 1)), 8)),
        max(0, min(int(hyperparameters.get("d", 1)), 2)),
        max(0, min(int(hyperparameters.get("q", 1)), 8)),
    )
    progress(25)
    validation_model = ARIMA(
        train, order=order, enforce_stationarity=False, enforce_invertibility=False
    ).fit()
    predicted_returns = np.asarray(validation_model.forecast(steps=len(test)))
    cap = max(
        0.01,
        min(float(hyperparameters.get("daily_return_cap", DEFAULT_DAILY_RETURN_CAP)), 0.3),
    )
    predicted_returns = np.clip(predicted_returns, -cap, cap)
    previous = prices[split : -1]
    actual = prices[split + 1 :]
    predicted = previous * np.exp(predicted_returns)
    metrics = metric_payload(actual, predicted, previous)
    metrics["loss_history"] = [metrics["mse"]]
    metrics["accuracy_history"] = [metrics["accuracy"]]
    progress(68)
    final_model = ARIMA(
        returns, order=order, enforce_stationarity=False, enforce_invertibility=False
    ).fit()
    joblib.dump(
        {
            "kind": "AR",
            "result": final_model,
            "order": order,
            "last_date": None,
            "last_price": float(prices[-1]),
            "daily_return_cap": cap,
            "target": "next_day_log_return",
        },
        artifact_path,
    )
    return metrics


def train_transformer(
    features: np.ndarray,
    prices: np.ndarray,
    hyperparameters: Dict[str, Any],
    artifact_path: Path,
    progress: ProgressCallback,
) -> Dict[str, Any]:
    x, y = make_sequences(features)
    x_train, x_test, y_train, y_test = split_sequences(x, y)
    feature_scaler = StandardScaler().fit(x_train.reshape(-1, x.shape[-1]))
    y_scaler = StandardScaler().fit(y_train.reshape(-1, 1))

    def scale_x(values):
        shape = values.shape
        return feature_scaler.transform(values.reshape(-1, shape[-1])).reshape(shape)

    x_train_scaled = scale_x(x_train)
    x_test_scaled = scale_x(x_test)
    y_train_scaled = y_scaler.transform(y_train.reshape(-1, 1))

    d_model = max(16, min(int(hyperparameters.get("d_model", 64)), 256))
    nhead = max(1, min(int(hyperparameters.get("num_heads", 4)), 8))
    while d_model % nhead:
        nhead -= 1
    config = {
        "input_dim": 6,
        "d_model": d_model,
        "nhead": nhead,
        "num_layers": max(1, min(int(hyperparameters.get("num_layers", 2)), 4)),
        "dim_feedforward": max(
            32, min(int(hyperparameters.get("dff", d_model * 2)), 512)
        ),
        "dropout": max(0.0, min(float(hyperparameters.get("dropout", 0.1)), 0.5)),
    }
    epochs = max(10, min(int(hyperparameters.get("num_epochs", 50)), 300))
    batch_size = max(8, min(int(hyperparameters.get("batch_size", 32)), 128))
    learning_rate = float(hyperparameters.get("learning_rate", 0.001))
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = ETFTransformer(**config).to(device)
    loader = DataLoader(
        TensorDataset(
            torch.tensor(x_train_scaled, dtype=torch.float32),
            torch.tensor(y_train_scaled, dtype=torch.float32),
        ),
        batch_size=batch_size,
        shuffle=True,
    )
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    criterion = nn.MSELoss()
    loss_history = []

    for epoch in range(epochs):
        model.train()
        losses = []
        for batch_x, batch_y in loader:
            batch_x, batch_y = batch_x.to(device), batch_y.to(device)
            optimizer.zero_grad()
            loss = criterion(model(batch_x), batch_y)
            loss.backward()
            optimizer.step()
            losses.append(loss.item())
        loss_history.append(float(np.mean(losses)))
        progress(20 + int(((epoch + 1) / epochs) * 60))

    model.eval()
    with torch.no_grad():
        predicted_scaled = (
            model(torch.tensor(x_test_scaled, dtype=torch.float32, device=device))
            .cpu()
            .numpy()
        )
    predicted_returns = y_scaler.inverse_transform(predicted_scaled).ravel()
    cap = max(
        0.01,
        min(float(hyperparameters.get("daily_return_cap", DEFAULT_DAILY_RETURN_CAP)), 0.3),
    )
    predicted_returns = np.clip(predicted_returns, -cap, cap)
    split_at = len(x_train)
    previous = prices[WINDOW_SIZE - 1 + split_at : -1]
    actual = prices[WINDOW_SIZE + split_at :]
    predicted = previous * np.exp(predicted_returns)
    metrics = metric_payload(actual, predicted, previous)
    metrics["loss_history"] = [round(value, 6) for value in loss_history[-30:]]
    metrics["accuracy_history"] = [metrics["accuracy"]]
    torch.save(
        {
            "kind": "TR",
            "state_dict": model.cpu().state_dict(),
            "config": config,
            "feature_scaler": feature_scaler,
            "y_scaler": y_scaler,
            "window_size": WINDOW_SIZE,
            "last_features": features[-WINDOW_SIZE:],
            "last_price": float(prices[-1]),
            "daily_return_cap": cap,
            "target": "next_day_log_return",
        },
        artifact_path,
    )
    return metrics


def train_model(
    model_id: str,
    model_type: str,
    rows: List[Dict[str, Any]],
    hyperparameters: Dict[str, Any],
    progress: ProgressCallback,
) -> Tuple[Dict[str, Any], str]:
    ARTIFACT_ROOT.mkdir(parents=True, exist_ok=True)
    suffix = ".pt" if model_type == "TR" else ".joblib"
    artifact_path = ARTIFACT_ROOT / f"{model_id}{suffix}"
    features, prices, split_events = prepare_market_data(rows)
    progress(15)
    if model_type in {"LR", "NN"}:
        metrics = train_sklearn(
            model_type, features, prices, hyperparameters, artifact_path, progress
        )
    elif model_type == "AR":
        metrics = train_arima(
            features, prices, hyperparameters, artifact_path, progress
        )
    elif model_type == "TR":
        metrics = train_transformer(
            features, prices, hyperparameters, artifact_path, progress
        )
    else:
        raise ValueError(f"不支援的模型類型：{model_type}")
    metrics["target"] = "next_day_log_return"
    metrics["split_adjustments"] = split_events
    progress(95)
    return metrics, str(artifact_path)


def next_return_feature_row(predicted_return: float) -> np.ndarray:
    return np.asarray(
        [
            0.0,
            max(predicted_return, 0.0),
            min(predicted_return, 0.0),
            predicted_return,
            0.0,
            abs(math.exp(predicted_return) - 1.0),
        ],
        dtype=float,
    )


def next_legacy_feature_row(
    window: np.ndarray, predicted_close: float
) -> np.ndarray:
    last = window[-1].copy()
    last[0] = last[3]
    last[3] = predicted_close
    last[1] = max(last[0], predicted_close)
    last[2] = min(last[0], predicted_close)
    last[5] = last[1] - last[2]
    return last


def predict_sklearn(bundle: Dict[str, Any], steps: int) -> float:
    window = np.asarray(bundle["last_features"], dtype=float)
    if bundle.get("target") != "next_day_log_return":
        for _ in range(steps):
            scaled = bundle["x_scaler"].transform(window.reshape(1, -1))
            predicted_scaled = bundle["estimator"].predict(scaled)
            predicted = float(
                bundle["y_scaler"]
                .inverse_transform(np.asarray(predicted_scaled).reshape(-1, 1))[0, 0]
            )
            window = np.vstack(
                (window[1:], next_legacy_feature_row(window, predicted))
            )
        return predicted
    price = float(bundle["last_price"])
    cap = float(bundle.get("daily_return_cap", DEFAULT_DAILY_RETURN_CAP))
    for _ in range(steps):
        flat = window.reshape(1, -1)
        scaled = bundle["x_scaler"].transform(flat)
        predicted_scaled = bundle["estimator"].predict(scaled)
        predicted_return = float(
            bundle["y_scaler"]
            .inverse_transform(np.asarray(predicted_scaled).reshape(-1, 1))[0, 0]
        )
        predicted_return = float(np.clip(predicted_return, -cap, cap))
        price *= math.exp(predicted_return)
        window = np.vstack(
            (window[1:], next_return_feature_row(predicted_return))
        )
    return price


def predict_transformer(bundle: Dict[str, Any], steps: int) -> float:
    window = np.asarray(bundle["last_features"], dtype=float)
    model = ETFTransformer(**bundle["config"])
    model.load_state_dict(bundle["state_dict"])
    model.eval()
    if bundle.get("target") != "next_day_log_return":
        for _ in range(steps):
            scaled = bundle["feature_scaler"].transform(window).reshape(
                1, *window.shape
            )
            with torch.no_grad():
                predicted_scaled = model(
                    torch.tensor(scaled, dtype=torch.float32)
                ).numpy()
            predicted = float(
                bundle["y_scaler"].inverse_transform(predicted_scaled)[0, 0]
            )
            window = np.vstack(
                (window[1:], next_legacy_feature_row(window, predicted))
            )
        return predicted
    price = float(bundle["last_price"])
    cap = float(bundle.get("daily_return_cap", DEFAULT_DAILY_RETURN_CAP))
    for _ in range(steps):
        scaled = bundle["feature_scaler"].transform(window).reshape(1, *window.shape)
        with torch.no_grad():
            predicted_scaled = model(torch.tensor(scaled, dtype=torch.float32)).numpy()
        predicted_return = float(
            bundle["y_scaler"].inverse_transform(predicted_scaled)[0, 0]
        )
        predicted_return = float(np.clip(predicted_return, -cap, cap))
        price *= math.exp(predicted_return)
        window = np.vstack(
            (window[1:], next_return_feature_row(predicted_return))
        )
    return price


def predict_model(artifact_uri: str, model_type: str, steps: int) -> float:
    steps = max(1, min(int(steps), 30))
    if model_type == "TR":
        bundle = torch.load(artifact_uri, map_location="cpu", weights_only=False)
        return predict_transformer(bundle, steps)
    bundle = joblib.load(artifact_uri)
    if model_type == "AR":
        if bundle.get("target") != "next_day_log_return":
            return float(np.asarray(bundle["result"].forecast(steps=steps))[-1])
        predicted_returns = np.asarray(bundle["result"].forecast(steps=steps))
        cap = float(bundle.get("daily_return_cap", DEFAULT_DAILY_RETURN_CAP))
        predicted_returns = np.clip(predicted_returns, -cap, cap)
        return float(bundle["last_price"] * np.exp(predicted_returns.sum()))
    return predict_sklearn(bundle, steps)

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List
from uuid import uuid4

import pandas as pd
import yfinance as yf

from config.database import collection_name_etf_data, db


target_etfs = {
    "0050": {"ticker": "0050.TW", "symbol_id": 50},
    "0052": {"ticker": "0052.TW", "symbol_id": 52},
    "0056": {"ticker": "0056.TW", "symbol_id": 56},
    "00632R": {"ticker": "00632R.TW", "symbol_id": "632R"},
    "00679B": {"ticker": "00679B.TWO", "symbol_id": "679B"},
    "00878": {"ticker": "00878.TW", "symbol_id": 878},
}

backup_collection = db["etf_data_backups"]


def _normalized_date(value: Any) -> str:
    return pd.to_datetime(value).strftime("%Y-%m-%d")


def _column_value(frame: pd.DataFrame, column: str, index: int):
    value = frame[column].iloc[index]
    if hasattr(value, "item"):
        return value.item()
    return value


def _download_raw_prices(ticker: str, start_date: str) -> pd.DataFrame:
    # Atlas 既有資料與 Yahoo 的 raw OHLC 完全一致，因此不可使用 auto_adjust。
    frame = yf.download(
        ticker,
        start=start_date,
        auto_adjust=False,
        actions=False,
        progress=False,
    )
    if frame is None or frame.empty:
        return pd.DataFrame()
    return frame.reset_index()


def _format_entries(frame: pd.DataFrame, symbol_id: Any) -> List[Dict[str, Any]]:
    entries = []
    for index in range(len(frame)):
        raw_date = pd.to_datetime(_column_value(frame, "Date", index))
        entries.append(
            {
                "trade_date": raw_date.strftime("%Y-%m-%d"),
                "symbol_id": symbol_id,
                "open_price": round(float(_column_value(frame, "Open", index)), 2),
                "high_price": round(float(_column_value(frame, "High", index)), 2),
                "low_price": round(float(_column_value(frame, "Low", index)), 2),
                "close_price": round(float(_column_value(frame, "Close", index)), 2),
                "volume": int(_column_value(frame, "Volume", index)),
                "ref_price": None,
                "amt": None,
                "next_up": None,
                "next_dn": None,
                "turn_over": None,
            }
        )
    return entries


def _validate_overlap(
    existing_rows: List[Dict[str, Any]],
    downloaded_entries: List[Dict[str, Any]],
    tolerance: float = 0.10,
) -> Dict[str, Any]:
    existing = {
        _normalized_date(row["trade_date"]): float(row["close_price"])
        for row in existing_rows
        if row.get("trade_date") and row.get("close_price") is not None
    }
    downloaded = {
        row["trade_date"]: float(row["close_price"]) for row in downloaded_entries
    }
    overlap = sorted(set(existing) & set(downloaded))
    if not overlap:
        return {"overlap_rows": 0, "max_close_difference": None}
    differences = [abs(existing[day] - downloaded[day]) for day in overlap]
    maximum = max(differences)
    if maximum > tolerance:
        raise ValueError(
            f"價格尺度驗證失敗：重疊日期最大收盤價差 {maximum:.4f}，"
            f"超過容許值 {tolerance:.2f}"
        )
    return {
        "overlap_rows": len(overlap),
        "max_close_difference": round(maximum, 4),
    }


def _backup_document(document: Dict[str, Any], run_id: str) -> None:
    backup_collection.insert_one(
        {
            "run_id": run_id,
            "filename": document["filename"],
            "created_at": datetime.now(timezone.utc),
            "reason": "before_incremental_market_data_update",
            "snapshot": document,
        }
    )


def auto_update_etf_data(dry_run: bool = True) -> Dict[str, Any]:
    """Preview or append raw Yahoo Finance OHLCV rows to Atlas.

    The function never rewrites cleaned historical rows. In write mode it
    creates one backup document per affected ticker and uses an optimistic
    last-date condition so concurrent updates cannot append the same batch.
    """

    run_id = str(uuid4())
    started_at = datetime.now(timezone.utc)
    results = []

    for filename, info in target_etfs.items():
        ticker_result: Dict[str, Any] = {
            "filename": filename,
            "ticker": info["ticker"],
            "status": "pending",
            "new_rows": 0,
        }
        try:
            document = collection_name_etf_data.find_one({"filename": filename})
            rows = (document or {}).get("data") or []
            if not document or not rows:
                raise ValueError("MongoDB 找不到既有清洗資料")

            rows.sort(key=lambda row: pd.to_datetime(row["trade_date"]))
            latest_date = _normalized_date(rows[-1]["trade_date"])
            overlap_start = (
                datetime.strptime(latest_date, "%Y-%m-%d") - timedelta(days=20)
            ).strftime("%Y-%m-%d")
            frame = _download_raw_prices(info["ticker"], overlap_start)
            if frame.empty:
                ticker_result.update(
                    status="up_to_date",
                    latest_before=latest_date,
                    latest_after=latest_date,
                )
                results.append(ticker_result)
                continue

            downloaded_entries = _format_entries(frame, info["symbol_id"])
            validation = _validate_overlap(rows[-20:], downloaded_entries)
            existing_dates = {
                _normalized_date(row["trade_date"])
                for row in rows
                if row.get("trade_date")
            }
            new_entries = [
                row
                for row in downloaded_entries
                if row["trade_date"] > latest_date
                and row["trade_date"] not in existing_dates
            ]
            new_entries.sort(key=lambda row: row["trade_date"])
            ticker_result.update(
                validation,
                latest_before=latest_date,
                latest_after=(
                    new_entries[-1]["trade_date"] if new_entries else latest_date
                ),
                new_rows=len(new_entries),
            )

            if not new_entries:
                ticker_result["status"] = "up_to_date"
            elif dry_run:
                ticker_result["status"] = "preview"
            else:
                _backup_document(document, run_id)
                result = collection_name_etf_data.update_one(
                    {
                        "filename": filename,
                        "$expr": {
                            "$eq": [
                                {"$arrayElemAt": ["$data.trade_date", -1]},
                                latest_date,
                            ]
                        },
                    },
                    {"$push": {"data": {"$each": new_entries}}},
                )
                if result.modified_count != 1:
                    raise RuntimeError(
                        "並發更新檢查失敗：資料在更新期間已被其他程序修改"
                    )
                ticker_result["status"] = "updated"
        except Exception as error:
            ticker_result.update(status="failed", error=str(error))
        results.append(ticker_result)

    return {
        "run_id": run_id,
        "dry_run": dry_run,
        "started_at": started_at.isoformat(),
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "updated_tickers": sum(
            item["status"] == "updated" for item in results
        ),
        "failed_tickers": sum(item["status"] == "failed" for item in results),
        "total_new_rows": sum(item.get("new_rows", 0) for item in results),
        "results": results,
    }


if __name__ == "__main__":
    import json
    import sys

    write_mode = "--apply" in sys.argv
    print(
        json.dumps(
            auto_update_etf_data(dry_run=not write_mode),
            ensure_ascii=False,
            indent=2,
        )
    )

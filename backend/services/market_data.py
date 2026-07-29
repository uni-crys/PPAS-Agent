"""Taiwan market-data freshness checks and the daily update scheduler."""

import asyncio
import threading
from datetime import date, datetime, time, timedelta
from typing import Any, Dict, Optional
from zoneinfo import ZoneInfo

import pandas as pd

from config.database import collection_name_etf_data, db
from utils.ETFdata_uploader import auto_update_etf_data


TAIPEI_TZ = ZoneInfo("Asia/Taipei")
MARKET_CLOSE_UPDATE_TIME = time(14, 30)
update_runs = db["market_data_update_runs"]
update_lock = threading.Lock()
scheduler_task: Optional[asyncio.Task] = None


def taipei_now() -> datetime:
    return datetime.now(TAIPEI_TZ)


def previous_weekday(day: date) -> date:
    candidate = day - timedelta(days=1)
    while candidate.weekday() >= 5:
        candidate -= timedelta(days=1)
    return candidate


def expected_market_date(now: Optional[datetime] = None) -> date:
    """Return the newest session date that can reasonably be available."""
    current = now or taipei_now()
    today = current.date()
    if today.weekday() >= 5:
        return previous_weekday(today)
    if current.time() < MARKET_CLOSE_UPDATE_TIME:
        return previous_weekday(today)
    return today


def latest_stored_market_date() -> Optional[date]:
    latest_dates = []
    for document in collection_name_etf_data.find(
        {}, {"data": {"$slice": -1}, "filename": 1}
    ):
        rows = document.get("data") or []
        if rows:
            parsed = pd.to_datetime(rows[-1].get("trade_date"), errors="coerce")
            if not pd.isna(parsed):
                latest_dates.append(parsed.date())
    # 所有支援標的都至少更新至此日期，才視為整體資料已同步。
    return min(latest_dates) if latest_dates else None


def ensure_market_data_current(
    reason: str,
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Update stale data once per expected session date.

    A weekday exchange holiday may look stale because no calendar is bundled.
    The persisted check record ensures that such a day is probed only once.
    """
    current = now or taipei_now()
    expected = expected_market_date(current)
    latest = latest_stored_market_date()
    if latest and latest >= expected:
        return {
            "status": "current",
            "latest_date": latest.isoformat(),
            "expected_date": expected.isoformat(),
        }

    check_id = f"auto:{expected.isoformat()}"
    previous = update_runs.find_one(
        {"id": check_id, "status": {"$in": ["completed", "up_to_date"]}}
    )
    if previous:
        return {
            "status": "already_checked",
            "latest_date": latest.isoformat() if latest else None,
            "expected_date": expected.isoformat(),
            "checked_at": previous.get("finished_at"),
        }

    with update_lock:
        previous = update_runs.find_one(
            {"id": check_id, "status": {"$in": ["completed", "up_to_date"]}}
        )
        if previous:
            return {
                "status": "already_checked",
                "latest_date": latest.isoformat() if latest else None,
                "expected_date": expected.isoformat(),
            }

        started_at = taipei_now().isoformat()
        update_runs.update_one(
            {"id": check_id},
            {
                "$set": {
                    "id": check_id,
                    "expected_date": expected.isoformat(),
                    "reason": reason,
                    "status": "running",
                    "started_at": started_at,
                }
            },
            upsert=True,
        )
        try:
            result = auto_update_etf_data(dry_run=False)
            latest_after = latest_stored_market_date()
            status = (
                "completed"
                if result["total_new_rows"] > 0
                else "up_to_date"
            )
            finished_at = taipei_now().isoformat()
            update_runs.update_one(
                {"id": check_id},
                {
                    "$set": {
                        "status": status,
                        "finished_at": finished_at,
                        "latest_after": (
                            latest_after.isoformat() if latest_after else None
                        ),
                        "result": result,
                    }
                },
            )
            return {
                "status": status,
                "latest_date": (
                    latest_after.isoformat() if latest_after else None
                ),
                "expected_date": expected.isoformat(),
                "new_rows": result["total_new_rows"],
            }
        except Exception as error:
            update_runs.update_one(
                {"id": check_id},
                {
                    "$set": {
                        "status": "failed",
                        "finished_at": taipei_now().isoformat(),
                        "error": str(error),
                    }
                },
            )
            # 資料更新失敗不應讓既有模型服務完全中斷。
            return {
                "status": "failed",
                "latest_date": latest.isoformat() if latest else None,
                "expected_date": expected.isoformat(),
                "error": str(error),
            }


def next_scheduled_time(now: Optional[datetime] = None) -> datetime:
    current = now or taipei_now()
    candidate = datetime.combine(
        current.date(), MARKET_CLOSE_UPDATE_TIME, tzinfo=TAIPEI_TZ
    )
    if candidate <= current:
        candidate += timedelta(days=1)
    while candidate.weekday() >= 5:
        candidate += timedelta(days=1)
    return candidate


async def market_data_scheduler() -> None:
    # 若服務在平日收盤後才啟動，立即補做當日唯一一次檢查。
    current = taipei_now()
    if (
        current.weekday() < 5
        and current.time() >= MARKET_CLOSE_UPDATE_TIME
    ):
        await asyncio.to_thread(
            ensure_market_data_current, "backend_startup_after_close"
        )

    while True:
        target = next_scheduled_time()
        delay = max(1.0, (target - taipei_now()).total_seconds())
        await asyncio.sleep(delay)
        await asyncio.to_thread(
            ensure_market_data_current, "weekday_14_30_scheduler"
        )


def start_market_data_scheduler() -> None:
    global scheduler_task
    if scheduler_task is None or scheduler_task.done():
        scheduler_task = asyncio.create_task(market_data_scheduler())


async def stop_market_data_scheduler() -> None:
    global scheduler_task
    if scheduler_task and not scheduler_task.done():
        scheduler_task.cancel()
        try:
            await scheduler_task
        except asyncio.CancelledError:
            pass
    scheduler_task = None

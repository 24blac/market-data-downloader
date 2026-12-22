import asyncio
import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import websockets

API = "wss://api.derivws.com/trading/v1/options/ws/public"
MAX_COUNT = 1000
RECV_TIMEOUT = 30
TIMEFRAMES = {"1h": 3600, "1m": 60}
OUTPUT_DIR = Path("data")


async def fetch_chunk(ws, symbol, granularity, count, end):
    request = {
        "ticks_history": symbol,
        "style": "candles",
        "granularity": granularity,
        "count": count,
        "end": str(end),
        "adjust_start_time": 1,
    }
    await ws.send(json.dumps(request))
    response = json.loads(await asyncio.wait_for(ws.recv(), timeout=RECV_TIMEOUT))
    if "error" in response:
        raise RuntimeError(f"Deriv API error: {response['error']}")
    return response.get("candles", [])


async def download_candles(symbol, timeframe_name, granularity, start, end):
    """Save completed candles with open >= start and close <= end (UTC epochs)."""
    print(f"Downloading {symbol} {timeframe_name} through "
          f"{datetime.fromtimestamp(end, tz=UTC).isoformat()}")
    all_candles = []
    earliest_epoch = None
    async with websockets.connect(API) as ws:
        cursor_end = end
        while True:
            candles = await fetch_chunk(ws, symbol, granularity, MAX_COUNT, cursor_end)
            if not candles:
                break
            chunk_earliest = min(candle["epoch"] for candle in candles)
            if earliest_epoch is not None and chunk_earliest >= earliest_epoch:
                break
            all_candles.extend(candles)
            earliest_epoch = chunk_earliest
            if earliest_epoch <= start:
                break
            cursor_end = earliest_epoch - 1
            await asyncio.sleep(0.3)

    if not all_candles:
        raise RuntimeError(f"No candles found for {symbol} ({timeframe_name})")

    df = pd.DataFrame(all_candles).drop_duplicates(subset="epoch")
    df = df.loc[(df["epoch"] >= start) & (df["epoch"] + granularity <= end)]
    df = df.sort_values("epoch").reset_index(drop=True)
    if df.empty:
        raise RuntimeError(f"No completed {timeframe_name} candles in the requested range")

    df["datetime"] = pd.to_datetime(df["epoch"], unit="s", utc=True)
    df = df.rename(columns={"open": "Open", "high": "High", "low": "Low", "close": "Close"})
    df = df[["datetime", "Open", "High", "Low", "Close"]]
    asset_folder = OUTPUT_DIR / symbol
    asset_folder.mkdir(parents=True, exist_ok=True)
    out_path = asset_folder / f"{timeframe_name}.csv"
    df.to_csv(out_path, index=False)
    print(f"Saved {len(df):,} candles to {out_path}")
    return out_path


async def download_asset(symbol, start, end, timeframes=None):
    """Download an asset into data/<symbol>/<timeframe>.csv."""
    if start < 0 or end <= start:
        raise ValueError("Require 0 <= start < end")
    selected = TIMEFRAMES if timeframes is None else timeframes
    if not selected:
        raise ValueError("Select at least one timeframe")
    if not re.fullmatch(r"[A-Za-z0-9_]{2,30}", symbol):
        raise ValueError("Symbol must contain 2–30 letters, numbers or underscores")
    if any(not re.fullmatch(r"[A-Za-z0-9_]+", name) or granularity not in
           (60, 120, 180, 300, 600, 900, 1800, 3600, 7200, 14400, 28800, 86400)
           for name, granularity in selected.items()):
        raise ValueError("Invalid timeframe name or granularity")
    # Sequential requests keep the number of concurrent API connections low.
    paths = []
    for name, granularity in selected.items():
        paths.append(await download_candles(symbol, name, granularity, start, end))
    return paths


def download_asset_sync(symbol, start, end, timeframes=None):
    return asyncio.run(download_asset(symbol, start, end, timeframes))


if __name__ == "__main__":
    raise SystemExit("Run main.py to configure and download candles.")

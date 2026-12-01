"""Fetch real daily market volume (USDT) from the Binance public API.

Writes data/out/market_daily.csv with columns: trade_date, symbol, quote_volume_usd.
No API key needed (public market data endpoint).
"""
import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

from config import PERIOD_START, PERIOD_END, SYMBOLS

HOSTS = ["https://api.binance.com", "https://data-api.binance.vision"]
OUT = Path(__file__).parent / "out" / "market_daily.csv"


def to_ms(d, end_of_day=False):
    dt = datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
    ms = int(dt.timestamp() * 1000)
    return ms + 86_400_000 - 1 if end_of_day else ms


def fetch(symbol):
    params = {
        "symbol": symbol,
        "interval": "1d",
        "startTime": to_ms(PERIOD_START),
        "endTime": to_ms(PERIOD_END, end_of_day=True),
        "limit": 1000,
    }
    last_err = None
    for host in HOSTS:  # fall back to the mirror if the main host is blocked
        try:
            r = requests.get(f"{host}/api/v3/klines", params=params, timeout=20)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            last_err = e
    raise RuntimeError(f"Could not fetch {symbol}: {last_err}")


def main():
    expected_days = (PERIOD_END - PERIOD_START).days + 1
    rows = []
    for sym in SYMBOLS:
        klines = fetch(sym)
        if len(klines) != expected_days:
            sys.exit(f"{sym}: got {len(klines)} days, expected {expected_days}")
        for k in klines:
            day = datetime.fromtimestamp(k[0] / 1000, tz=timezone.utc).date()
            rows.append((day.isoformat(), sym, round(float(k[7]), 2)))  # index 7 = quote asset volume
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["trade_date", "symbol", "quote_volume_usd"])
        w.writerows(rows)
    print(f"Wrote {len(rows)} rows ({len(SYMBOLS)} symbols x {expected_days} days) to {OUT}")


if __name__ == "__main__":
    main()

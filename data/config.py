"""Shared settings: the 26-week reporting period (Mon 1 Jun - Sun 29 Nov 2026)."""
from datetime import date

PERIOD_START = date(2026, 6, 1)   # Monday
PERIOD_END = date(2026, 11, 29)   # Sunday, last full week before build
SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]
SEED = 42

"""Shared settings: the 26-week reporting period (Mon 1 Jun - Sun 29 Nov 2026)."""
from datetime import date

PERIOD_START = date(2026, 6, 1)   # Monday
PERIOD_END = date(2026, 11, 29)   # Sunday, last full week before build
SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]
SEED = 42

# Realistic scale: these 300 VIPs' total volume = 3% of the 5-coin market volume.
VIP_SHARE_OF_MARKET = 0.03

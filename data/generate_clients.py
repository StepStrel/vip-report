"""Generate 300 synthetic VIP clients + daily volume, with 5 planted scenarios.

Reads data/out/market_daily.csv (run fetch_market.py first).
Writes data/out/clients.csv, data/out/daily_volume.csv,
and the answer key to .answer_key/planted_scenarios.json (not committed).
Fixed seed: same output every run.
"""
import json
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from config import PERIOD_START, PERIOD_END, SEED, VIP_SHARE_OF_MARKET

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "out"
KEY = ROOT / ".answer_key" / "planted_scenarios.json"
rng = np.random.default_rng(SEED)

N_EXISTING, N_NEW = 240, 60
TYPES = ["individual_trader", "fund", "market_maker", "broker"]
TYPE_P = [0.55, 0.20, 0.10, 0.15]
REGIONS = ["MENA", "Europe", "Asia", "CIS", "Africa"]
REGION_P = [0.35, 0.20, 0.25, 0.10, 0.10]
PRODUCTS = ["spot", "futures", "options"]
MIX = {  # average product mix by client type
    "individual_trader": [0.60, 0.35, 0.05],
    "fund": [0.40, 0.45, 0.15],
    "market_maker": [0.15, 0.75, 0.10],
    "broker": [0.80, 0.18, 0.02],
}
ACTIVE_P = {"individual_trader": 0.93, "fund": 0.97, "market_maker": 0.99, "broker": 0.98}
WEEKEND = {"individual_trader": 0.85, "fund": 0.4, "market_maker": 0.9, "broker": 0.4}
TICKET = {"individual_trader": 2_000, "fund": 10_000, "market_maker": 1_000, "broker": 5_000}  # avg USD per trade
# vip tier cut-offs by size percentile (skewed low: most clients tier 1-3)
TIER_SHARE = [0.30, 0.22, 0.16, 0.10, 0.08, 0.06, 0.04, 0.025, 0.015]

days = pd.date_range(PERIOD_START, PERIOD_END, freq="D")
last_week = days[-7:]


def market_daily_total():
    m = pd.read_csv(OUT / "market_daily.csv", parse_dates=["trade_date"])
    return m.groupby("trade_date")["quote_volume_usd"].sum().reindex(days)


def make_clients():
    n = N_EXISTING + N_NEW
    ids = [f"C{i:04d}" for i in range(1, n + 1)]
    ctype = rng.choice(TYPES, n, p=TYPE_P)
    region = rng.choice(REGIONS, n, p=REGION_P)
    # heavy-tailed daily base size (USD): lognormal
    base = rng.lognormal(mean=np.log(1.5e6), sigma=1.75, size=n)
    base[N_EXISTING:] *= 0.4  # new clients start smaller
    # tier from size rank, with a little noise so it only *correlates*
    score = np.log(base) + rng.normal(0, 0.4, n)
    pct = pd.Series(score).rank(pct=True).to_numpy()
    cuts = np.cumsum(TIER_SHARE)
    tier = np.searchsorted(cuts, pct, side="left") + 1
    tier = np.clip(tier, 1, 9)
    onboard = []
    for i in range(n):
        if i < N_EXISTING:
            onboard.append(pd.Timestamp("2023-01-01") + timedelta(days=int(rng.integers(0, 1247))))
        else:  # new clients: weeks 1-16 only, so 30-day activation is fully observable
            onboard.append(pd.Timestamp(PERIOD_START) + timedelta(days=int(rng.integers(0, 112))))
    am = [f"AM-{rng.integers(1, 9):02d}" for _ in range(n)]
    return pd.DataFrame({
        "client_id": ids, "client_type": ctype, "region": region, "vip_tier": tier,
        "onboarded_at": [d.date() for d in onboard], "account_manager": am, "_base": base,
    })


def main():
    mkt_total = market_daily_total()
    mkt = (mkt_total / mkt_total.mean()).to_numpy()
    c = make_clients()
    n_days = len(days)
    weekend = days.dayofweek >= 5

    # per-client daily volume matrix (before scenarios)
    active_from = np.zeros(len(c), dtype=int)   # first index the client may trade
    active_to = np.full(len(c), n_days)          # exclusive end index

    existing = c.index[:N_EXISTING]
    rank = c.loc[existing, "_base"].rank(ascending=False).astype(int)
    order = rank.sort_values().index.to_list()   # existing clients, biggest first

    # --- Scenario 5: activation of the 60 new clients ---
    new_idx = list(c.index[N_EXISTING:])
    rng.shuffle(new_idx)
    fast, slow, never = new_idx[:21], new_idx[21:36], new_idx[36:]
    first_trade = {}
    for i in new_idx:
        ob = (pd.Timestamp(c.at[i, "onboarded_at"]) - pd.Timestamp(PERIOD_START)).days
        if i in fast:
            delay = int(rng.integers(0, 8))
        elif i in slow:
            delay = int(rng.integers(8, 31))
        else:
            active_from[i] = n_days  # never trades
            continue
        active_from[i] = ob + delay
        first_trade[c.at[i, "client_id"]] = delay

    # pick planted clients from distinct rank bands so scenarios never overlap
    decliner = order[11]                       # rank 12: a top-20 client
    shifters = order[20:23]                    # ranks 21-23
    data_err = order[30]                       # rank 31
    dormant_pool = order[40:200]
    dormant = list(rng.choice(dormant_pool, 40, replace=False))

    # --- Scenario 1: dormant (stopped 91-150 days before period end) ---
    dormant_info = {}
    for i in dormant:
        stop = n_days - int(rng.integers(91, 151))
        active_to[i] = stop
        dormant_info[c.at[i, "client_id"]] = str(days[stop - 1].date())

    # shifters must be spot-heavy for the shift to be visible
    for i in shifters:
        c.at[i, "client_type"] = "broker"

    planted = {decliner, data_err, *shifters}
    rows = []
    for i, r in c.iterrows():
        mix = rng.dirichlet(np.array(MIX[r.client_type]) * 40)
        for d in range(active_from[i], active_to[i]):
            # planted clients trade every day so their signal is clean
            p_active = 1.0 if i in planted else ACTIVE_P[r.client_type]
            if d == active_from[i]:
                p_active = 1.0  # first trading day is exact (activation scenario)
            if rng.random() > p_active:
                continue
            vol_day = r._base * mkt[d] * rng.lognormal(0, 0.15)
            if weekend[d]:
                vol_day *= WEEKEND[r.client_type]
            day_mix = mix.copy()
            # --- Scenario 2: product shift in the final week (spot -> futures, total same) ---
            if i in shifters and days[d] in last_week:
                moved = day_mix[0] * 0.8
                day_mix[0] -= moved
                day_mix[1] += moved
            # --- Scenario 3: real decliner, -50% in the final week ---
            if i == decliner and days[d] in last_week:
                vol_day *= 0.5
            for p, share in zip(PRODUCTS, day_mix):
                v = vol_day * share
                if v < 1_000:
                    continue
                rows.append([r.client_id, days[d].date(), p, v, TICKET[r.client_type]])

    dv = pd.DataFrame(rows, columns=["client_id", "trade_date", "product", "volume_usd", "ticket"])
    # Rescale so total VIP volume = VIP_SHARE_OF_MARKET of the real market volume.
    # One factor for everyone, so every relative pattern (and planted scenario) is unchanged.
    dv["volume_usd"] *= VIP_SHARE_OF_MARKET * mkt_total.sum() / dv["volume_usd"].sum()
    dv["volume_usd"] = dv["volume_usd"].round(2)
    dv["trade_count"] = (dv["volume_usd"] / dv.pop("ticket")).astype(int).clip(lower=1)

    # --- Scenario 4: data errors ---
    err_id = c.at[data_err, "client_id"]
    err_day = last_week[2].date()  # Wednesday of the final week
    dup = dv[(dv.client_id == err_id) & (dv.trade_date == err_day)]
    if dup.empty:
        raise SystemExit("data-error client did not trade on the chosen day; change seed")
    dv = pd.concat([dv] + [dup] * 4, ignore_index=True)  # day loaded 5 times by a bad import
    protected = {c.at[i, "client_id"] for i in [decliner, data_err, *shifters]}
    candidates = dv[~dv.client_id.isin(protected) & (pd.to_datetime(dv.trade_date) < last_week[0] - timedelta(days=35))]
    bad = candidates.sample(7, random_state=SEED).index
    dv.loc[bad[:4], "volume_usd"] = np.nan
    dv.loc[bad[4:], "volume_usd"] = -dv.loc[bad[4:], "volume_usd"]
    bad_rows = dv.loc[bad, ["client_id", "trade_date", "product"]].astype(str).to_dict("records")

    dv = dv.sample(frac=1, random_state=SEED).reset_index(drop=True)  # no tidy ordering
    c.drop(columns="_base").to_csv(OUT / "clients.csv", index=False)
    dv.to_csv(OUT / "daily_volume.csv", index=False)

    key = {
        "dormant_clients": dormant_info,
        "product_shift_clients": [c.at[i, "client_id"] for i in shifters],
        "real_decliner": c.at[decliner, "client_id"],
        "data_error": {"duplicated_client": err_id, "duplicated_day": str(err_day),
                       "copies_total": 5, "null_or_negative_rows": bad_rows},
        "activation": {"fast_0_7d": len(fast), "slow_8_30d": len(slow), "never": len(never),
                       "days_to_first_trade": first_trade},
    }
    KEY.parent.mkdir(exist_ok=True)
    KEY.write_text(json.dumps(key, indent=2))
    print(f"clients: {len(c)}  daily_volume rows: {len(dv)}")


if __name__ == "__main__":
    main()

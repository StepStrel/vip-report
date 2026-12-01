"""Run sql/01-09 against Supabase and write report/data.json for the page.

Usage: python3 scripts/build_report.py
"""
import json
import os
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
SQL = ROOT / "sql"
load_dotenv(ROOT / ".env")

FILES = {
    "dq": ("01_data_quality.sql", ["duplicate_rows", "null_rows", "negative_rows", "missing_market_days", "duplicate_clients"]),
    "weekly": ("02_weekly_volume.sql", ["week_start", "vip_volume", "vip_wow_pct", "active_clients"]),
    "market": ("03_market_vs_vip.sql", ["week_start", "market_volume", "market_wow_pct"]),
    "conc": ("04_concentration.sql", ["week_start", "top10_share_pct"]),
    "movers": ("05_movers.sql", ["client_id", "client_type", "account_manager", "change_pct",
                                 "market_adj_change_pct", "spot_adj_change_pct", "market_change_pct"]),
    "reasons": ("06_product_shift.sql", ["client_id", "reason"]),
    "activation": ("07_activation.sql", ["new_clients", "within_7d", "within_30d", "never", "median_days_to_first_trade"]),
    "dormant": ("08_dormant.sql", ["client_id"]),
    "react": ("09_reactivation_score.sql", ["client_id", "client_type", "account_manager",
                                            "past_avg_daily_volume", "days_dormant", "score"]),
}


def clean(v):
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, datetime):  # date_trunc('week', ...) returns a timestamp
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    return v


def run(cur, key):
    name, cols = FILES[key]
    path = SQL / name
    if not path.exists():
        raise SystemExit(f"Missing {name}. Write it first (see sql/README.md).")
    cur.execute(path.read_text())
    rows = [{k: clean(v) for k, v in r.items()} for r in cur.fetchall()]
    missing = [c for c in cols if rows and c not in rows[0]]
    if missing:
        raise SystemExit(f"{name} is missing columns: {missing}")
    print(f"{name}: {len(rows)} rows")
    return rows


def main():
    with psycopg2.connect(os.environ["DATABASE_URL"]) as conn, \
            conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        r = {k: run(cur, k) for k in FILES}

    weeks = {w["week_start"]: dict(w) for w in r["weekly"]}
    for m in r["market"]:
        weeks[m["week_start"]].update(market_volume=m["market_volume"], market_wow_pct=m["market_wow_pct"])
    for c in r["conc"]:
        weeks[c["week_start"]]["top10_share_pct"] = c["top10_share_pct"]
    wk = [weeks[k] for k in sorted(weeks)]
    first, last = wk[0], wk[-1]
    for w in wk:
        w["vip_index"] = round(w["vip_volume"] / first["vip_volume"] * 100, 1)
        w["market_index"] = round(w["market_volume"] / first["market_volume"] * 100, 1)

    reasons = {x["client_id"]: x["reason"] for x in r["reasons"]}
    movers = [{**m, "reason": reasons.get(m["client_id"], "unclassified")} for m in r["movers"]]
    dq = dict(r["dq"][0])
    dq["duplicate_clients"] = [c.strip() for c in (dq["duplicate_clients"] or "").split(",") if c.strip()]
    week_end = date.fromisoformat(last["week_start"]).toordinal() + 6

    data = {
        "meta": {"period_start": first["week_start"], "week_start": last["week_start"],
                 "week_end": date.fromordinal(week_end).isoformat()},
        "kpis": {"vip_volume": last["vip_volume"], "vip_wow_pct": last["vip_wow_pct"],
                 "market_wow_pct": last["market_wow_pct"],
                 "market_vs_4wk_pct": movers[0]["market_change_pct"] if movers else None,
                 "top10_share_pct": last["top10_share_pct"], "active_clients": last["active_clients"]},
        "weekly": wk,
        "movers": movers,
        "reactivation": r["react"],
        "dormant_count": len(r["dormant"]),
        "activation": r["activation"][0],
        "data_quality": dq,
    }
    (ROOT / "report" / "data.json").write_text(json.dumps(data, indent=2))
    print("Wrote report/data.json")


if __name__ == "__main__":
    main()

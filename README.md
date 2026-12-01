# Weekly VIP Client Report (sample)

A one-page weekly report for a crypto exchange's VIP client team: trading volume vs the market,
top-10 client concentration, flagged movers (with the *reason* they moved), dormant-client
reactivation shortlist, new-client activation, and data quality. Built in SQL on Postgres (Supabase).

> **Client-level data is synthetic and generated for demonstration. Market data is real (Binance public API). Independent project, not affiliated with Binance.**

**Live report:** https://vipreport.stepstrel.com · **PDF:** [report.pdf](report/report.pdf)

![screenshot](screenshot.png)

## What it shows
- **Market-adjusted movers.** A client down 40% means nothing if the market fell 35%. Each client is compared to its prior 4-week average, then adjusted for the market's move.
- **Product-shift check.** Some "decliners" just moved from spot to futures. That's still our volume, so they're not escalated.
- **Data quality first.** A day loaded 5 times by a bad import would show up as a fake spike. It's caught and excluded.
- **Reactivation score.** Past daily volume × recency (90 ÷ days dormant), excluding accounts with data issues. Ranks where to spend a limited outreach budget.

## Data
- `market_daily`: daily USDT volume for BTC, ETH, SOL, BNB, XRP (Binance `/api/v3/klines`, quote volume), 1 Jun to 29 Nov 2026.
- `clients` + `daily_volume`: 300 synthetic VIP clients (fixed seed). Daily volume follows the real market, with heavy-tailed client sizes and planted scenarios (dormant clients, product shift, a real decliner, data errors, slow activators).

## Notes on the data
- **Scale:** synthetic VIP volume is set to 3% of the 5-coin market volume (`VIP_SHARE_OF_MARKET` in `data/config.py`).
- **The August spike is real.** Week of 17 Aug is +235% vs the week before. Market data has all 182 days for every coin (no gaps). It's a rally: BTC went from ~$63K to ~$78K on 19–21 Aug and ETH rose 17.5% on 19 Aug alone, and volume surged with it. The week before (10–16 Aug) was quiet, with a very low weekend.

## Run it
```sh
pip install -r requirements.txt
echo "DATABASE_URL=<Supabase session-pooler connection string>" > .env
./rebuild.sh                # fetch -> generate -> load -> run SQL -> data.json
cd report && python3 -m http.server   # open http://localhost:8000
```

## Structure
```
data/      fetch_market.py, generate_clients.py, config.py (period + seed)
sql/       00_schema.sql + 01–09 queries (one business question each)
scripts/   load_supabase.py, build_report.py, check_scenarios.py
report/    index.html (Chart.js), data.json, report.pdf  (the folder that gets published)
```

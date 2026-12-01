# Your SQL: what each file must return

`scripts/build_report.py` runs these files in order and reads the columns below **by name**.
Column order doesn't matter; extra columns are ignored. Percentages are written like `-51.2` (not `-0.512`).
Week = Monday to Sunday (`date_trunc('week', trade_date)`). "4-week average" = the 4 weeks *before* the last week.

| File | Rows | Required columns |
|---|---|---|
| `01_data_quality.sql` | 1 | `duplicate_rows`, `null_rows`, `negative_rows`, `missing_market_days`, `duplicate_clients` (text, e.g. `'C0124'`) |
| `02_weekly_volume.sql` | 1 per week | `week_start`, `vip_volume`, `vip_wow_pct`, `active_clients` |
| `03_market_vs_vip.sql` | 1 per week | `week_start`, `market_volume`, `market_wow_pct` |
| `04_concentration.sql` | 1 per week | `week_start`, `top10_share_pct` |
| `05_movers.sql` | 1 per flagged client | `client_id`, `client_type`, `account_manager`, `change_pct`, `market_adj_change_pct`, `spot_adj_change_pct`, `market_change_pct` |
| `06_product_shift.sql` | 1 per flagged client | `client_id`, `reason` (one of: `real decline: escalate to AM`, `product shift to futures`, `data error: excluded`, `real increase`) |
| `07_activation.sql` | 1 | `new_clients`, `within_7d`, `within_30d`, `never`, `median_days_to_first_trade` |
| `08_dormant.sql` | 1 per dormant client | `client_id` |
| `09_reactivation_score.sql` | top 50 | `client_id`, `client_type`, `account_manager`, `past_avg_daily_volume`, `days_dormant`, `score` |

Hints, not answers:
- Run 01 first; use clean rows (no duplicates / nulls / negatives) for 02–04 and 07–09.
- 05 needs **two** checks: total volume, and volume per product. A client can be flat in total but −80% in spot.
- Market-adjusted change = `(1 + client change) / (1 + market change) - 1`.
- Only flag clients with meaningful size (e.g. 4-week average ≥ $5M a week), or tiny accounts will flood the list.

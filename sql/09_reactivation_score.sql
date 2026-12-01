-- Business question: with a limited budget, which 50 dormant clients should we try to win back first?
-- Score = past average daily volume x recency factor (90 / days dormant).
-- Quiet for 90 days -> factor 1.0; quiet for 180 days -> 0.5 (harder to win back).
-- Skips clients with any data-quality issue: we can't trust their history.

with flagged as (
  select client_id from daily_volume where volume_usd is null or volume_usd < 0
  union
  select client_id from daily_volume
  group by client_id, trade_date, product, volume_usd, trade_count
  having count(*) > 1
)
select client_id, client_type, account_manager,
       past_avg_daily_volume, days_dormant,
       round(past_avg_daily_volume * 90.0 / days_dormant) as score
from dormant_clients
where client_id not in (select client_id from flagged)
order by score desc
limit 50;

-- Business question: of clients onboarded during the period, how fast do they start trading?

with new_clients as (
  select client_id, onboarded_at
  from clients
  where onboarded_at >= (select min(trade_date) from market_daily)   -- joined during the period
),
first_trade as (
  select n.client_id,
         min(v.trade_date) - n.onboarded_at as days_to_first_trade   -- null if never traded
  from new_clients n
  left join clean_volume v using (client_id)                         -- LEFT JOIN keeps non-traders
  group by n.client_id, n.onboarded_at
)
select count(*)                                                  as new_clients,
       count(*) filter (where days_to_first_trade <= 7)          as within_7d,
       count(*) filter (where days_to_first_trade <= 30)         as within_30d,
       count(*) filter (where days_to_first_trade is null)       as never,
       percentile_cont(0.5) within group (order by days_to_first_trade) as median_days_to_first_trade
from first_trade;

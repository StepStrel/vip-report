-- Business question: how much did VIP clients trade each week, and how did it change vs last week?

with weekly as (
  select date_trunc('week', trade_date)::date as week_start,   -- Monday of each week
         sum(volume_usd)                      as vip_volume,
         count(distinct client_id)            as active_clients  -- clients who traded that week
  from clean_volume
  group by 1
)
select week_start,
       vip_volume,
       -- LAG looks at the previous row (the week before) when rows are ordered by week.
       round(100 * (vip_volume / lag(vip_volume) over (order by week_start) - 1), 1) as vip_wow_pct,
       active_clients
from weekly
order by week_start;

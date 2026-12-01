-- Business question: how dependent are we on our 10 biggest clients, and is it getting worse?

with client_week as (
  select date_trunc('week', trade_date)::date as week_start,
         client_id,
         sum(volume_usd)                      as volume
  from clean_volume
  group by 1, 2
),
ranked as (
  -- RANK restarts at 1 for every week (PARTITION BY) and gives 1 to the biggest client.
  select *, rank() over (partition by week_start order by volume desc) as rk
  from client_week
)
select week_start,
       round(100 * sum(volume) filter (where rk <= 10) / sum(volume), 1) as top10_share_pct
from ranked
group by week_start
order by week_start;

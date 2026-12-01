-- Business question: which clients moved a lot last week, after removing the market's own move?
-- Flags a client if total volume is +/-40% vs their 4-week average (market-adjusted),
-- OR if their spot volume alone fell 40%+ (catches clients that only switched product).
-- Uses raw volume with duplicates ON PURPOSE, so a fake spike from bad data shows up here
-- and gets labelled "data error" in 06 instead of being silently hidden.
-- Saved as a view so 06 can reuse the list.

create or replace view movers with (security_invoker = true) as
with weeks as (
  select max(date_trunc('week', trade_date))::date as last_week from market_daily
),
market as (
  -- Market change: last week vs the average of the 4 weeks before it.
  select sum(quote_volume_usd) filter (where date_trunc('week', trade_date) = w.last_week)
         / (sum(quote_volume_usd) filter (where trade_date >= w.last_week - 28 and trade_date < w.last_week) / 4)
         - 1 as market_change
  from market_daily, weeks w
),
by_product as (
  -- Each client's volume per product: last week, and average of the 4 weeks before.
  select v.client_id, v.product,
         coalesce(sum(v.volume_usd) filter (where v.trade_date >= w.last_week), 0)             as last_week,
         coalesce(sum(v.volume_usd) filter (where v.trade_date >= w.last_week - 28
                                              and v.trade_date <  w.last_week), 0) / 4         as avg_4wk
  from daily_volume v, weeks w
  where v.volume_usd >= 0                            -- skip nulls/negatives
    and v.trade_date >= w.last_week - 28
  group by 1, 2
),
totals as (
  select client_id, sum(last_week) as last_week, sum(avg_4wk) as avg_4wk
  from by_product
  group by 1
  having sum(avg_4wk) >= 250000                       -- only meaningful clients: $250K+ a week
),
spot as (
  select client_id, last_week, avg_4wk from by_product
  where product = 'spot' and avg_4wk >= 250000
),
changes as (
  -- change = last / avg - 1
  -- market-adjusted = (1 + client change) / (1 + market change) - 1
  select t.client_id,
         t.last_week / t.avg_4wk - 1                                        as change,
         (t.last_week / t.avg_4wk) / (1 + m.market_change) - 1             as adj_change,
         (s.last_week / s.avg_4wk) / (1 + m.market_change) - 1             as spot_adj_change,
         m.market_change
  from totals t
  cross join market m
  left join spot s using (client_id)
)
select ch.client_id, c.client_type, c.account_manager,
       round(100 * ch.change, 1)          as change_pct,
       round(100 * ch.adj_change, 1)      as market_adj_change_pct,
       round(100 * ch.spot_adj_change, 1) as spot_adj_change_pct,
       round(100 * ch.market_change, 1)   as market_change_pct
from changes ch
join clients c using (client_id)
where abs(ch.adj_change) >= 0.4          -- total moved 40%+ either way
   or ch.spot_adj_change <= -0.4;        -- or spot alone dropped 40%+

select * from movers order by market_adj_change_pct;

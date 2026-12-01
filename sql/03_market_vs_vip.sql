-- Business question: each week, did VIP volume move with the market or against it?
-- If VIP fell 20% and the market fell 20%, that's the market, not us.

with market as (
  select date_trunc('week', trade_date)::date as week_start,
         sum(quote_volume_usd)                as market_volume   -- 5 coins added together
  from market_daily
  group by 1
),
vip as (
  select date_trunc('week', trade_date)::date as week_start,
         sum(volume_usd)                      as vip_volume
  from clean_volume
  group by 1
),
changes as (
  select m.week_start, m.market_volume, v.vip_volume,
         round(100 * (m.market_volume / lag(m.market_volume) over (order by m.week_start) - 1), 1) as market_wow_pct,
         round(100 * (v.vip_volume    / lag(v.vip_volume)    over (order by m.week_start) - 1), 1) as vip_wow_pct
  from market m
  join vip v using (week_start)
)
select *,
       vip_wow_pct - market_wow_pct as vip_minus_market_pct   -- positive = we did better than the market
from changes
order by week_start;

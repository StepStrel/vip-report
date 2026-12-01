-- Business question: for each flagged mover, did the volume really leave,
-- or did it just move between spot, futures and options? Gives every mover a reason.

with weeks as (
  select max(date_trunc('week', trade_date))::date as last_week from market_daily
),
product_change as (
  -- Dollar change per product: last week minus the 4-week average.
  select v.client_id,
         sum(case when v.product = 'spot'    then v.volume_usd end) filter (where v.trade_date >= w.last_week)
       - sum(case when v.product = 'spot'    then v.volume_usd end) filter (where v.trade_date <  w.last_week) / 4 as spot_change_usd,
         sum(case when v.product = 'futures' then v.volume_usd end) filter (where v.trade_date >= w.last_week)
       - sum(case when v.product = 'futures' then v.volume_usd end) filter (where v.trade_date <  w.last_week) / 4 as futures_change_usd
  from clean_volume v, weeks w
  where v.trade_date >= w.last_week - 28
    and v.client_id in (select client_id from movers)
  group by 1
),
bad_data as (
  -- Clients with duplicated rows (same check as 01).
  select distinct client_id
  from daily_volume
  group by client_id, trade_date, product, volume_usd, trade_count
  having count(*) > 1
)
select m.client_id,
       round(p.spot_change_usd)    as spot_change_usd,
       round(p.futures_change_usd) as futures_change_usd,
       case
         when m.client_id in (select client_id from bad_data)
           then 'data error: excluded'
         when abs(m.market_adj_change_pct) < 40           -- total roughly stable...
          and p.spot_change_usd < 0 and p.futures_change_usd > 0   -- ...spot down, futures up
           then 'product shift to futures'
         when m.market_adj_change_pct <= -40
           then 'real decline: escalate to AM'
         else 'real increase'
       end as reason
from movers m
left join product_change p using (client_id)
order by reason, m.client_id;

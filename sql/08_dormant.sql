-- Business question: which clients used to trade meaningfully but have gone quiet for 90+ days?
-- Saved as a view so 09 can score them.

create or replace view dormant_clients with (security_invoker = true) as
with history as (
  select client_id,
         max(trade_date)                              as last_trade_date,
         count(distinct trade_date)                   as active_days,
         sum(volume_usd) / count(distinct trade_date) as past_avg_daily_volume
  from clean_volume
  group by client_id
)
select h.client_id, c.client_type, c.account_manager,
       h.last_trade_date,
       (select max(trade_date) from market_daily) - h.last_trade_date as days_dormant,
       h.active_days,
       round(h.past_avg_daily_volume) as past_avg_daily_volume
from history h
join clients c using (client_id)
where h.last_trade_date <= (select max(trade_date) from market_daily) - 90   -- quiet for 90+ days
  and h.past_avg_daily_volume >= 100000;                                     -- was meaningful: $100K+/day

select * from dormant_clients order by past_avg_daily_volume desc;

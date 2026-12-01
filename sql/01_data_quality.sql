-- Business question: is the data safe to report on?
-- Looks for duplicated rows, null volumes, negative volumes and missing market days.
-- Run this first: every other number depends on clean data.

with duplicates as (
  -- Group rows that are identical in every column. A group with more than 1 row is a duplicate.
  select client_id, trade_date, product, volume_usd, trade_count,
         count(*) as copies
  from daily_volume
  group by client_id, trade_date, product, volume_usd, trade_count
  having count(*) > 1
),
expected_market_days as (
  -- Every day in the period x every symbol = the rows we SHOULD have.
  select d::date as trade_date, s.symbol
  from generate_series((select min(trade_date) from market_daily),
                       (select max(trade_date) from market_daily),
                       interval '1 day') as d
  cross join (select distinct symbol from market_daily) as s
)
select
  (select coalesce(sum(copies - 1), 0) from duplicates)          as duplicate_rows,      -- extra copies only
  (select string_agg(distinct client_id, ', ') from duplicates)  as duplicate_clients,
  (select count(*) from daily_volume where volume_usd is null)   as null_rows,
  (select count(*) from daily_volume where volume_usd < 0)       as negative_rows,
  (select count(*)                                                -- expected rows with no match = missing
     from expected_market_days e
     left join market_daily m using (trade_date, symbol)
     where m.symbol is null)                                     as missing_market_days;

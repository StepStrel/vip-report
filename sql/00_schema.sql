-- Setup (from the spec): the three tables. Run once; load_supabase.py runs it for you.
create table if not exists clients (
  client_id        text primary key,
  client_type      text not null,
  region           text not null,
  vip_tier         int  not null,
  onboarded_at     date not null,
  account_manager  text not null
);

create table if not exists daily_volume (
  client_id    text references clients(client_id),
  trade_date   date not null,
  product      text not null,           -- spot | futures | options
  volume_usd   numeric,                 -- may contain planted errors
  trade_count  int
);

create table if not exists market_daily (
  trade_date        date not null,
  symbol            text not null,
  quote_volume_usd  numeric not null,
  primary key (trade_date, symbol)
);

-- Lock tables from Supabase's public web API (no policies = no API access).
-- The SQL Editor and the direct database connection used by the scripts are unaffected.
alter table clients      enable row level security;
alter table daily_volume enable row level security;
alter table market_daily enable row level security;

-- CLEAN VIEW: the data-quality fix, written once and reused by most queries.
-- A "view" is a saved query that behaves like a table.
-- It keeps one copy of each duplicated row (DISTINCT) and drops null or negative volumes.
-- security_invoker = the view follows the same access rules as the tables (stays locked from the web API).
create or replace view clean_volume with (security_invoker = true) as
select distinct client_id, trade_date, product, volume_usd, trade_count
from daily_volume
where volume_usd is not null      -- drop missing volumes
  and volume_usd >= 0;            -- drop impossible negative volumes

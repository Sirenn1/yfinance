{{ config(materialized='table', table_type='iceberg', format='parquet') }}

select
  trade_date,
  ticker,
  close,
  volume,
  daily_return_pct,
  ma_20,
  close > ma_20 as above_ma_20
from (
  select *, row_number() over (partition by ticker order by trade_date desc) as rn
  from {{ ref('gold_daily_metrics') }}
)
where rn = 1
order by daily_return_pct desc

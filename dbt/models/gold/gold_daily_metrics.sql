{{ config(materialized='table', table_type='iceberg', format='parquet') }}

select
  trade_date,
  ticker,
  close,
  volume,
  round((close / lag(close) over (partition by ticker order by trade_date) - 1) * 100, 2) as daily_return_pct,
  round(avg(close) over (partition by ticker order by trade_date rows between 19 preceding and current row), 2) as ma_20
from {{ ref('silver_prices') }}
where close is not null

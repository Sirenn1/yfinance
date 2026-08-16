{{ config(
    materialized='incremental',
    table_type='iceberg',
    incremental_strategy='merge',
    unique_key=['ticker','trade_date'],
    format='parquet',
    partitioned_by=['month(trade_date)']
) }}

with src as (
  select
    ticker,
    trade_date,
    open,
    high,
    low,
    close,
    adj_close,
    cast(volume as bigint) as volume,
    run_date,
    row_number() over (
      partition by ticker, trade_date
      order by run_date desc
    ) as rn
  from {{ source('bronze', 'prices') }}
  {% if is_incremental() %}
  where run_date >= cast(date_add('day', -7, current_date) as varchar)
  {% endif %}
)

select ticker, trade_date, open, high, low, close, adj_close, volume
from src
where rn = 1

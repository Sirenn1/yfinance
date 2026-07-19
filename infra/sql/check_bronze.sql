SELECT count(*) AS total_rows,
       count(DISTINCT ticker) AS tickers,
       min(trade_date) AS first_day,
       max(trade_date) AS last_day
FROM bronze_prices
WHERE run_date = '2026-11-22'

SELECT count(*) AS total_rows,
       count(DISTINCT (ticker, trade_date)) AS unique_rows,
       count(DISTINCT ticker) AS tickers,
       sum(cast(close as decimal(18,4))) AS sum_close,
       sum(volume) AS sum_volume
FROM silver_prices

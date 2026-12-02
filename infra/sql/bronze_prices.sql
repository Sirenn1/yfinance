CREATE EXTERNAL TABLE IF NOT EXISTS bronze_prices (
  ticker     string,
  trade_date date,
  open       double,
  high       double,
  low        double,
  close      double,
  adj_close  double,
  volume     double
)
PARTITIONED BY (run_date string)
STORED AS PARQUET
LOCATION 's3://YOUR_BUCKET/bronze/prices/'
TBLPROPERTIES (
  'projection.enabled' = 'true',
  'projection.run_date.type' = 'date',
  'projection.run_date.range' = '2026-01-01,NOW',
  'projection.run_date.format' = 'yyyy-MM-dd',
  'storage.location.template' = 's3://YOUR_BUCKET/bronze/prices/run_date=${run_date}/'
)

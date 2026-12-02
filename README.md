# IDX Stock Data Pipeline

A daily batch pipeline for stock prices of companies on the Indonesia Stock Exchange (IDX). It pulls prices from Yahoo Finance, stores them in S3 and builds Silver and Gold tables with dbt on Athena, using the **Medallion Architecture** (Bronze, Silver, Gold). Airflow runs it from Docker on a local machine. Terraform creates the AWS resources.

## Architecture

```
yfinance
   |
   v
Airflow (Docker, local)
   |  extract_to_s3 -> skip_if_no_data -> validate_bronze -> dbt_build
   v
S3  bronze/prices/run_date=YYYY-MM-DD/part-N.parquet
   |
   v
Glue Data Catalog + Athena (partition projection, no crawler)
   |
   v
dbt-athena
   |-- silver_prices          Iceberg, MERGE on (ticker, trade_date)
   |-- gold_daily_metrics     Iceberg, daily return and 20 day moving average
   '-- gold_latest_snapshot   Iceberg, last row per ticker

Terraform: S3 bucket, Glue database, Athena workgroup, IAM policy, budget alert
```

![Airflow DAG](screenshots/DAG.png)

## Layers

| Layer  | Table | Description |
|--------|-------|-------------|
| Bronze | `bronze_prices` | Raw yfinance data in long format: `ticker, trade_date, open, high, low, close, adj_close, volume`. Partitioned by `run_date`. `volume` is a double because yfinance returns floats. |
| Silver | `silver_prices` | One row per (ticker, trade_date), deduplicated, `volume` cast to bigint. Partitioned by month. |
| Gold   | `gold_daily_metrics` | Per ticker per day: `close, volume, daily_return_pct, ma_20` (partial window at the start, rounded to 2 decimals). |
| Gold   | `gold_latest_snapshot` | Latest day per ticker with the `above_ma_20` flag, sorted by daily return. |

## Results

- Full history loaded once on 2026-11-22: 2,472,615 rows for 781 of 782 tickers, trade dates 2000-03-30 to 2026-11-20. UNIT.JK has no data on Yahoo.
- Daily runs read the last 7 days of Yahoo data, and the Silver MERGE reads the last 7 days of Bronze, because Yahoo restates old prices after splits and dividends.
- Idempotency: running `dbt run -s silver_prices` again leaves the table the same. Row count, unique (ticker, trade_date), tickers, `sum(close)` and `sum(volume)` are identical before and after. Test: `RUN_AWS_TESTS=1 pytest tests/test_idempotency.py` (hits AWS, skipped by default).
- Reconciliation (`python -m reference.reconcile`): dbt Gold against the old pandas logic on the same Bronze data, all 2,472,615 rows, `daily_return_pct` and `ma_20` within 0.01: 100% match. Against the old reference CSV (2,317 rows with a full 20 day window): 97.1% match. All 67 mismatches are in the 23 tickers where Yahoo restated the close between the two pulls.
- dbt tests: 8 pass and 2 warn. Yahoo has 16 rows with `high < low` and 101 rows with `close` outside `low`/`high` (mostly 2007-02-02), the same in raw Bronze. They only warn, and fail above 30 and 200.
- Airflow: the DAG ran 3 times in Docker with no failed runs (screenshot above).

## Design decisions

- No Glue crawler. A crawler bills by DPU-hour, so the Bronze table is created once from `infra/sql/bronze_prices.sql` and uses partition projection on `run_date`.
- dbt owns the Silver and Gold tables. Terraform does not create them, because dbt-athena can delete S3 files if a model shares a name or location with an existing table.
- dbt runs in its own virtualenv inside the Airflow image, because Airflow and dbt have conflicting dependencies.
- The Athena workgroup stops any query that scans more than 100 MB.

## How to run

You need Python 3.12, Terraform, Docker and an AWS profile. The files use the profile `yfin2` in `ap-southeast-2`. Change `.env`, `infra/variables.tf` and `dbt/profiles.yml` if yours are different.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then fill in the values

aws login --profile yfin2

cd infra
cp terraform.tfvars.example terraform.tfvars   # put your email and bucket name
terraform init
terraform apply
cd ..

python infra/run_sql.py infra/sql/bronze_prices.sql    # create the Bronze table (once)
python -c "from extract.ingestion import run_bronze; run_bronze(period='max')"   # full history (once)
python extract/upload.py

python -m venv dbt/.venv
dbt/.venv/bin/pip install -r dbt/requirements.txt      # Windows: dbt\.venv\Scripts\pip
cd dbt && ../dbt/.venv/bin/dbt deps --profiles-dir . && ../dbt/.venv/bin/dbt build --profiles-dir .
```

Airflow:

```bash
docker compose -f docker/docker-compose.yml up -d --build
```

Open http://localhost:8080. The login password is in `docker compose -f docker/docker-compose.yml logs airflow`. The container reads your `~/.aws` folder, so your AWS login must be valid when a run starts. The DAG is scheduled `30 17 * * 1-5` in `Asia/Jakarta`.

Tests (no network, no AWS):

```bash
pytest
```

## Repo layout

```
extract/    yfinance download, upload to S3, bronze checks, ticker list in extract/config/config
infra/      Terraform, SQL for the Bronze table, run_sql.py
dbt/        models (silver, gold), sources, tests
dags/       Airflow DAG
docker/     Dockerfile and docker-compose.yml
tests/      pytest
reference/  old pandas silver and gold code, and the reconciliation script
```

## Ticker list

`extract/config/config/DaftarSaham.csv` is the full list of IDX-listed companies. `load_data.py` in the same folder removes stocks on the special monitoring board (*Pemantauan Khusus*) and adds the `.JK` suffix used by Yahoo Finance. The result is `emiten_code_only.csv`.

## Planned improvements

Not done yet.

- Weekly Iceberg maintenance DAG for `silver_prices`: `OPTIMIZE ... REWRITE DATA USING BIN_PACK` then `VACUUM`, because the daily MERGE leaves small files and old snapshots behind. The exact Athena syntax is not checked yet. Gold is rebuilt every run, so check if it also needs it.
- GitHub Actions CI with no AWS credentials: `terraform fmt -check`, `terraform validate` (with `init -backend=false`), `ruff check`, `pytest` and `dbt parse`. Commit `.terraform.lock.hcl` so CI uses the same provider versions.
- Run the daily DAG for 2 to 4 weeks, then read the real cost in Cost Explorer and write the number here. Stop and investigate if the first week is over $0.30.
- A separate IAM user for the pipeline. The `aws login` session expires, so the 17:30 schedule only runs while someone is logged in.
- Run `terraform destroy` and apply again once, to prove a clean teardown.

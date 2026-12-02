import glob
import os
from pathlib import Path

import boto3
import pandas as pd
from dotenv import load_dotenv

from infra.run_sql import run_sql

load_dotenv()
ROOT = Path(__file__).resolve().parents[1]
TOLERANCE = 0.01


def load_gold():
    query_id = run_sql("select * from gold_daily_metrics", fetch=False)
    session = boto3.Session(profile_name=os.environ["AWS_PROFILE"], region_name=os.environ["AWS_REGION"])
    csv_path = ROOT / "reference" / "baseline_data" / "gold_from_athena.csv"
    session.client("s3").download_file(os.environ["S3_BUCKET"], f"athena-results/{query_id}.csv", str(csv_path))
    gold = pd.read_csv(csv_path, parse_dates=["trade_date"])
    return gold.rename(columns={"trade_date": "date"})


def pandas_gold(bronze):
    df = bronze.dropna(subset=["close"]).sort_values(["ticker", "date"])
    by_ticker = df.groupby("ticker")["close"]
    df["daily_return_pct"] = (by_ticker.pct_change() * 100).round(2)
    df["ma_20"] = by_ticker.transform(lambda s: s.rolling(20, min_periods=1).mean()).round(2)
    return df


def match_rate(left, right, name):
    both = left.merge(right, on=["ticker", "date"], suffixes=("_dbt", "_ref"))
    ret_ok = ((both["daily_return_pct_dbt"] - both["daily_return_pct_ref"]).abs().round(4) <= TOLERANCE) | (
        both["daily_return_pct_dbt"].isna() & both["daily_return_pct_ref"].isna()
    )
    ma_ok = (both["ma_20_dbt"] - both["ma_20_ref"]).abs().round(4) <= TOLERANCE
    print(f"{name}: dbt rows {len(left)}, ref rows {len(right)}, joined {len(both)}")
    print(f"  daily_return_pct match: {ret_ok.mean():.4%}")
    print(f"  ma_20 match: {ma_ok.mean():.4%}")
    print(f"  both match: {(ret_ok & ma_ok).mean():.4%}")
    return both[~(ret_ok & ma_ok)]


if __name__ == "__main__":
    gold = load_gold()

    files = glob.glob(str(ROOT / "extract" / "bronze" / "prices" / "run_date=*" / "part-*.parquet"))
    bronze = pd.concat(pd.read_parquet(f) for f in files).rename(columns={"trade_date": "date"})
    bronze["date"] = pd.to_datetime(bronze["date"])
    bad = match_rate(gold, pandas_gold(bronze), "same bronze, full history")
    print(bad.head(5).to_string())

    ref = pd.read_csv(ROOT / "reference" / "baseline_data" / "reference_daily_metrics.csv", parse_dates=["date"])
    ref = ref.sort_values(["ticker", "date"])
    ref = ref[ref.groupby("ticker").cumcount() >= 19]
    bad = match_rate(gold, ref, "old pandas csv, rows with a full 20 day window")
    print(bad.head(5).to_string())

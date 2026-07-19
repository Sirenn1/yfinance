import os
from datetime import date
from pathlib import Path

import boto3
from dotenv import load_dotenv

load_dotenv()


def upload_bronze(run_date=None, folder=None):
    run_date = run_date or date.today().isoformat()
    base_dir = Path(__file__).resolve().parents[1]

    if folder is None:
        folder = base_dir / "extract" / "bronze" / "prices" / f"run_date={run_date}"
    folder = Path(folder)

    session = boto3.Session(profile_name=os.environ["AWS_PROFILE"], region_name=os.environ["AWS_REGION"])
    s3 = session.client("s3")
    bucket = os.environ["S3_BUCKET"]

    files_uploaded = 0
    for file in sorted(folder.glob("part-*.parquet")):
        key = f"bronze/prices/run_date={run_date}/{file.name}"
        s3.upload_file(str(file), bucket, key)
        files_uploaded += 1
        print(f"uploaded {file.name} to s3://{bucket}/{key}")

    print(f"Upload done: {files_uploaded} files for run_date={run_date}")
    return {"run_date": run_date, "files_uploaded": files_uploaded}


if __name__ == "__main__":
    upload_bronze()

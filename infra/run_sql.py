import os
import sys
import time
from pathlib import Path

import boto3
from dotenv import load_dotenv

load_dotenv()


def run_sql(sql_text, fetch=True):
    session = boto3.Session(profile_name=os.environ["AWS_PROFILE"], region_name=os.environ["AWS_REGION"])
    athena = session.client("athena")

    query_id = athena.start_query_execution(
        QueryString=sql_text,
        QueryExecutionContext={"Database": os.environ["GLUE_DATABASE"]},
        WorkGroup=os.environ["ATHENA_WORKGROUP"],
    )["QueryExecutionId"]

    while True:
        info = athena.get_query_execution(QueryExecutionId=query_id)["QueryExecution"]
        state = info["Status"]["State"]
        if state in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(1)

    print(f"state: {state}")
    if state != "SUCCEEDED":
        print(info["Status"].get("StateChangeReason"))
        return None

    scanned_mb = info["Statistics"]["DataScannedInBytes"] / 1024 / 1024
    print(f"scanned: {scanned_mb:.2f} MB")

    if not fetch:
        return query_id

    result = athena.get_query_results(QueryExecutionId=query_id)
    rows = [[col.get("VarCharValue") for col in row["Data"]] for row in result["ResultSet"]["Rows"]]
    for row in rows:
        print(row)
    return rows


if __name__ == "__main__":
    sql_path = Path(sys.argv[1])
    sql_text = sql_path.read_text().replace("YOUR_BUCKET", os.environ["S3_BUCKET"])
    run_sql(sql_text)

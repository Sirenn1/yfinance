import tempfile
from datetime import date, timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.python import PythonOperator, ShortCircuitOperator
from airflow.sdk import DAG


def extract_to_s3():
    from extract.ingestion import run_bronze
    from extract.upload import upload_bronze

    start = (date.today() - timedelta(days=7)).isoformat()
    with tempfile.TemporaryDirectory() as folder:
        result = run_bronze(start=start, output_dir=folder)
        if result["rows_written"] > 0:
            upload_bronze(run_date=result["run_date"], folder=folder)
    return result


def skip_if_no_data(ti):
    from extract.validate import has_rows

    return has_rows(ti.xcom_pull(task_ids="extract_to_s3"))


def validate_bronze(ti):
    from extract.validate import check_bronze

    check_bronze(ti.xcom_pull(task_ids="extract_to_s3"))


with DAG(
    dag_id="yfinance_lakehouse",
    schedule="30 17 * * 1-5",
    start_date=pendulum.datetime(2026, 11, 1, tz="Asia/Jakarta"),
    catchup=False,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
) as dag:
    extract = PythonOperator(task_id="extract_to_s3", python_callable=extract_to_s3)
    check_data = ShortCircuitOperator(task_id="skip_if_no_data", python_callable=skip_if_no_data)
    validate = PythonOperator(task_id="validate_bronze", python_callable=validate_bronze)
    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=(
            "rm -rf /tmp/dbt_run && mkdir /tmp/dbt_run && cd /opt/airflow/repo/dbt && "
            "cp -r models dbt_project.yml packages.yml package-lock.yml profiles.yml /tmp/dbt_run/ && "
            "cd /tmp/dbt_run && "
            "/home/airflow/dbt-venv/bin/dbt deps --profiles-dir . && "
            "/home/airflow/dbt-venv/bin/dbt build --profiles-dir ."
        ),
    )

    extract >> check_data >> validate >> dbt_build

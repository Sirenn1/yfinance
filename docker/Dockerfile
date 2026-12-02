FROM apache/airflow:3.4.0-python3.12

RUN pip install --no-cache-dir yfinance pyarrow python-dotenv "botocore[crt]"

COPY dbt/requirements.txt /tmp/dbt-requirements.txt
RUN python -m venv /home/airflow/dbt-venv \
    && /home/airflow/dbt-venv/bin/pip install --no-cache-dir -r /tmp/dbt-requirements.txt

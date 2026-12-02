import os
import subprocess
from pathlib import Path

import pytest

from infra.run_sql import run_sql

ROOT = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(os.environ.get("RUN_AWS_TESTS") != "1", reason="set RUN_AWS_TESTS=1, this hits AWS")


def fingerprint():
    return run_sql((ROOT / "infra" / "sql" / "check_silver.sql").read_text())[1]


def run_silver():
    dbt = ROOT / "dbt" / ".venv" / "Scripts" / "dbt.exe"
    subprocess.run(
        [str(dbt), "run", "-s", "silver_prices", "--project-dir", "dbt", "--profiles-dir", "dbt"],
        cwd=ROOT,
        check=True,
    )


def test_silver_run_twice_gives_same_table():
    before = fingerprint()
    run_silver()
    after = fingerprint()
    assert before == after

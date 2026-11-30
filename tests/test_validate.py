import pytest

from extract.validate import check_bronze, has_rows

GOOD = {"rows_written": 3900, "tickers_returned": 781}


def test_good_run_passes():
    check_bronze(GOOD)


def test_holiday_has_no_rows():
    assert not has_rows({"rows_written": 0, "tickers_returned": 0})
    assert has_rows(GOOD)


def test_too_few_tickers_fails():
    with pytest.raises(ValueError):
        check_bronze({"rows_written": 3900, "tickers_returned": 100})


def test_too_few_rows_fails():
    with pytest.raises(ValueError):
        check_bronze({"rows_written": 200, "tickers_returned": 781})

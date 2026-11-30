MIN_TICKERS = 600
MIN_ROWS = 1500


def has_rows(result):
    return result["rows_written"] > 0


def check_bronze(result):
    if result["tickers_returned"] < MIN_TICKERS or result["rows_written"] < MIN_ROWS:
        raise ValueError(
            f"bronze too small: {result['rows_written']} rows, {result['tickers_returned']} tickers "
            f"(need {MIN_ROWS} rows and {MIN_TICKERS} tickers)"
        )

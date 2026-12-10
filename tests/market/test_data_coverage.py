from tests.factories import bar, insert_bars, make_import, ts

COVERAGE = """SELECT symbol, timeframe_code, first_ts, last_ts, bar_count, last_import_status
              FROM market.v_data_coverage WHERE symbol = %s AND timeframe_code = %s"""


def test_coverage_reports_range_count_and_latest_import(conn):
    insert_bars(conn, "ES", "1d", [bar("2026-01-05T00:00+00:00", 1, 1, 1, 1),
                                   bar("2026-01-06T00:00+00:00", 2, 2, 2, 2)])
    make_import(conn, "ES", "1d", status="failed")
    row = conn.execute(COVERAGE, ("ES", "1d")).fetchone()
    assert row == ("ES", "1d", ts("2026-01-05T00:00+00:00"), ts("2026-01-06T00:00+00:00"), 2, "failed")


def test_failed_import_without_bars_is_visible(conn):
    make_import(conn, "QQQ", "1h", status="failed")
    assert conn.execute(COVERAGE, ("QQQ", "1h")).fetchone() == ("QQQ", "1h", None, None, 0, "failed")


def test_pairs_without_imports_are_not_listed(conn):
    assert conn.execute(COVERAGE, ("MES", "4h")).fetchone() is None
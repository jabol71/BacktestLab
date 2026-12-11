from decimal import Decimal

import pytest

from backtest_app.importer.load import ImportResult, last_bar_ts, run_import
from tests.factories import bar, instrument_id, ts

START, END = ts("2026-03-02T00:00+00:00"), ts("2026-03-03T00:00+00:00")
TWO_BARS = [bar("2026-03-02T14:00+00:00", 100, 102, 99, 101, 10),
            bar("2026-03-02T15:00+00:00", 101, 103, 100, 102, 20)]


class FakeFetch:
    """Udaje yfinance: zapamiętuje wywołania i zwraca przygotowane świece albo rzuca błąd."""

    def __init__(self, bars=(), error=None):
        self.bars, self.error, self.calls = list(bars), error, []

    def __call__(self, ticker, timeframe_code, start, end):
        self.calls.append((ticker, timeframe_code, start, end))
        if self.error:
            raise self.error
        return self.bars


def run(conn, fetch, symbol="NQ", tf="1h", start=START, end=END):
    conn.execute("SELECT 1")  # otwiera niejawną transakcję: bloki run_import staną się savepointami
    return run_import(conn, symbol, tf, start, end, fetch)


def stored(conn, symbol="NQ"):
    return conn.execute("""SELECT ts, close, data_import_id FROM market.price_bar
                           WHERE instrument_id = %s ORDER BY ts""", (instrument_id(conn, symbol),)).fetchall()


def import_row(conn, import_id):
    return conn.execute("""
        SELECT s.name, t.code, d.range_from, d.range_to, d.status, d.rows_inserted, d.error_message,
               d.started_at IS NOT NULL, d.finished_at IS NOT NULL
        FROM market.data_import d
        JOIN market.data_source s ON s.id = d.data_source_id
        JOIN market.timeframe t ON t.id = d.timeframe_id
        WHERE d.id = %s""", (import_id,)).fetchone()


def test_successful_import_stores_bars_and_logs_import(conn):
    result = run(conn, FakeFetch(TWO_BARS))
    assert result == ImportResult(result.import_id, "success", 2, 0)
    assert [(r[0], r[1]) for r in stored(conn)] == [(TWO_BARS[0][0], Decimal("101")), (TWO_BARS[1][0], Decimal("102"))]
    assert import_row(conn, result.import_id) == ("yfinance", "1h", START, END, "success", 2, None, True, True)


def test_fetcher_gets_yfinance_ticker_and_range(conn):
    fetch = FakeFetch()
    run(conn, fetch, symbol="MES", tf="5m")
    assert fetch.calls == [("MES=F", "5m", START, END)]


def test_empty_response_is_a_successful_import(conn):
    result = run(conn, FakeFetch([]))
    assert (result.status, result.rows_inserted) == ("success", 0)


def test_reimport_overwrites_existing_bars(conn):
    first = run(conn, FakeFetch(TWO_BARS))
    second = run(conn, FakeFetch([bar("2026-03-02T15:00+00:00", 101, 104, 100, 103.5, 25)]))
    assert stored(conn) == [(TWO_BARS[0][0], Decimal("101"), first.import_id),
                            (TWO_BARS[1][0], Decimal("103.5"), second.import_id)]


def test_partitions_are_created_for_every_year(conn):
    bars = [bar("2033-12-31T23:00+00:00", 1, 1, 1, 1), bar("2034-01-01T00:00+00:00", 1, 1, 1, 1)]
    run(conn, FakeFetch(bars), start=ts("2033-12-01T00:00+00:00"), end=ts("2034-02-01T00:00+00:00"))
    parts = conn.execute("SELECT tableoid::regclass::text FROM market.price_bar ORDER BY ts").fetchall()
    assert [p[0] for p in parts] == ["market.price_bar_y2033", "market.price_bar_y2034"]


def test_fetch_error_marks_import_failed(conn):
    result = run(conn, FakeFetch(error=RuntimeError("Yahoo nie odpowiada")))
    assert (result.status, result.error) == ("failed", "Yahoo nie odpowiada")
    assert import_row(conn, result.import_id)[4:] == ("failed", None, "Yahoo nie odpowiada", True, True)
    assert stored(conn) == []


def test_failed_load_leaves_no_bars(conn):
    too_big = bar("2026-03-02T16:00+00:00", 1e11, 1e11, 1e11, 1e11)  # NUMERIC(18,8) mieści 10 cyfr przed przecinkiem
    result = run(conn, FakeFetch([*TWO_BARS, too_big]))
    assert result.status == "failed"
    assert stored(conn) == []


def test_ctrl_c_marks_import_failed_and_stops(conn):
    before = conn.execute("SELECT coalesce(max(id), 0) FROM market.data_import").fetchone()[0]
    with pytest.raises(KeyboardInterrupt):
        run(conn, FakeFetch(error=KeyboardInterrupt()))
    status = conn.execute("SELECT status FROM market.data_import WHERE id > %s", (before,)).fetchone()[0]
    assert status == "failed"


def test_unknown_symbol_is_rejected_before_logging_import(conn):
    before = conn.execute("SELECT count(*) FROM market.data_import").fetchone()[0]
    with pytest.raises(ValueError):
        run(conn, FakeFetch(), symbol="AAPL")
    assert conn.execute("SELECT count(*) FROM market.data_import").fetchone()[0] == before


def test_last_bar_ts(conn):
    assert last_bar_ts(conn, "NQ", "1h") is None
    run(conn, FakeFetch(TWO_BARS))
    assert last_bar_ts(conn, "NQ", "1h") == TWO_BARS[1][0]
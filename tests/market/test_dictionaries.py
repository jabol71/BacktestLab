from datetime import time

import pytest
from psycopg import errors


def codes(conn, sql):
    return [r[0] for r in conn.execute(sql)]


def test_dictionaries_are_seeded(conn):
    assert set(codes(conn, "SELECT code FROM market.asset_class")) == {"STOCK", "ETF", "CRYPTO", "FUTURE", "INDEX"}
    assert set(codes(conn, "SELECT code FROM market.exchange")) == {"CME", "NASDAQ", "NYSE", "BINANCE"}
    assert set(codes(conn, "SELECT name FROM market.data_source")) == {"yfinance", "CSV"}


def test_timeframes_are_seeded_in_order(conn):
    assert codes(conn, "SELECT code FROM market.timeframe ORDER BY duration") == ["1m", "5m", "15m", "30m", "1h", "4h", "1d", "1w"]


def test_cme_equity_index_sessions(conn):
    rows = conn.execute("""
        SELECT h.timezone, s.session_type, s.start_time, s.end_time
        FROM market.trading_hours h JOIN market.trading_session s ON s.trading_hours_id = h.id
        WHERE h.name = 'CME Equity Index' ORDER BY s.session_type""").fetchall()
    assert rows == [("America/Chicago", "ETH", time(17, 0), time(16, 0)),
                    ("America/Chicago", "RTH", time(8, 30), time(15, 0))]

def test_crypto_schedule_has_no_sessions(conn):
    count = conn.execute("""
        SELECT count(s.id) FROM market.trading_hours h
        LEFT JOIN market.trading_session s ON s.trading_hours_id = h.id
        WHERE h.name = 'Crypto 24/7'""").fetchone()[0]
    assert count == 0

def add_session(conn, session_type):
    conn.execute("""
        INSERT INTO market.trading_session (trading_hours_id, session_type, start_time, end_time)
        SELECT id, %s, '12:00', '13:00' FROM market.trading_hours WHERE name = 'US Equities'""", (session_type,))

def test_session_type_must_be_rth_or_eth(conn):
    with pytest.raises(errors.CheckViolation), conn.transaction():
        add_session(conn, "LUNCH")


def test_one_session_of_each_type_per_schedule(conn):
    with pytest.raises(errors.UniqueViolation), conn.transaction():
        add_session(conn, "RTH")

def test_timeframe_duration_must_be_positive(conn):
    with pytest.raises(errors.CheckViolation), conn.transaction():
        conn.execute("INSERT INTO market.timeframe (code,duration) VALUES ('0m', interval '0')")


def test_deleting_schedule_deletes_its_sessions(conn):
    hid = conn.execute("INSERT INTO market.trading_hours (name, timezone) VALUES ('TEST', 'UTC') RETURNING id").fetchone()[0]
    conn.execute("""INSERT INTO market.trading_session (trading_hours_id, session_type, start_time, end_time)
                    VALUES (%s, 'RTH', '09:00', '10:00')""", (hid,))
    conn.execute("DELETE FROM market.trading_hours WHERE id = %s", (hid,))
    assert conn.execute("SELECT count(*) FROM market.trading_session WHERE trading_hours_id = %s", (hid,)).fetchone()[0] == 0


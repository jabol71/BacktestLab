from decimal import Decimal

import pytest
from psycopg import errors

YFINANCE = {"NQ": "NQ=F", "MNQ": "MNQ=F", "ES": "ES=F", "MES": "MES=F",
            "SPY": "SPY", "QQQ": "QQQ", "BTC-USD": "BTC-USD"}


def test_nq_contract_specification(conn):
    row = conn.execute("""
        SELECT a.code, e.code, h.name, i.currency, i.tick_size, i.point_value
        FROM market.instrument i
        JOIN market.asset_class a ON a.id = i.asset_class_id
        JOIN market.exchange e ON e.id = i.exchange_id
        JOIN market.trading_hours h ON h.id = i.trading_hours_id
        WHERE i.symbol = 'NQ'""").fetchone()
    assert row == ("FUTURE", "CME", "CME Equity Index", "USD", Decimal("0.25"), Decimal("20"))


@pytest.mark.parametrize("symbol,point_value", [("MNQ", "2"), ("ES", "50"), ("MES", "5"), ("SPY", "1")])
def test_point_values(conn, symbol, point_value):
    value = conn.execute("SELECT point_value FROM market.instrument WHERE symbol = %s", (symbol,)).fetchone()[0]
    assert value == Decimal(point_value)


def test_every_seeded_instrument_has_yfinance_symbol(conn):
    rows = conn.execute("""
        SELECT i.symbol, m.external_symbol FROM market.instrument_source_symbol m
        JOIN market.instrument i ON i.id = m.instrument_id
        JOIN market.data_source s ON s.id = m.data_source_id
        WHERE s.name = 'yfinance'""").fetchall()
    assert dict(rows) == YFINANCE


def copy_nq(conn, symbol, tick_size):
    conn.execute("""
        INSERT INTO market.instrument (symbol, name, asset_class_id, exchange_id, trading_hours_id, currency, tick_size, point_value)
        SELECT %s, name, asset_class_id, exchange_id, trading_hours_id, currency, %s, point_value
        FROM market.instrument WHERE symbol = 'NQ'""", (symbol, tick_size))


def test_tick_size_must_be_positive(conn):
    with pytest.raises(errors.CheckViolation), conn.transaction():
        copy_nq(conn, "BAD", 0)


def test_symbol_unique_per_exchange(conn):
    with pytest.raises(errors.UniqueViolation), conn.transaction():
        copy_nq(conn, "NQ", Decimal("0.25"))


def map_to_csv(conn, symbol, external):
    conn.execute("""
        INSERT INTO market.instrument_source_symbol (instrument_id, data_source_id, external_symbol)
        SELECT i.id, s.id, %s FROM market.instrument i, market.data_source s
        WHERE i.symbol = %s AND s.name = 'CSV'""", (external, symbol))


def test_external_symbol_unique_per_source(conn):
    map_to_csv(conn, "NQ", "NQ")
    with pytest.raises(errors.UniqueViolation), conn.transaction():
        map_to_csv(conn, "ES", "NQ")
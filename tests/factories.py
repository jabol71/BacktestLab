from datetime import datetime
from decimal import Decimal


def ts(iso: str) -> datetime:
    return datetime.fromisoformat(iso)


def bar(at: str, o, h, l, c, v=0) -> tuple:
    """Świeca jako krotka (ts, open, high, low, close, volume)."""
    return (ts(at), *(Decimal(str(x)) for x in (o, h, l, c, v)))


def instrument_id(conn, symbol: str) -> int:
    return conn.execute("SELECT id FROM market.instrument WHERE symbol = %s", (symbol,)).fetchone()[0]


def timeframe_id(conn, code: str) -> int:
    return conn.execute("SELECT id FROM market.timeframe WHERE code = %s", (code,)).fetchone()[0]


def make_import(conn, symbol: str, timeframe_code: str, status: str = "success", source: str = "yfinance") -> int:
    return conn.execute("""
        INSERT INTO market.data_import (instrument_id, data_source_id, timeframe_id, range_from, range_to, status)
        SELECT i.id, s.id, t.id, '2000-01-01 00:00+00', '2040-01-01 00:00+00', %s
        FROM market.instrument i, market.data_source s, market.timeframe t
        WHERE i.symbol = %s AND s.name = %s AND t.code = %s
        RETURNING id""", (status, symbol, source, timeframe_code)).fetchone()[0]


def insert_bars(conn, symbol: str, timeframe_code: str, bars: list[tuple], import_id: int | None = None) -> int:
    if import_id is None:
        import_id = make_import(conn, symbol, timeframe_code)
    iid, tid = instrument_id(conn, symbol), timeframe_id(conn, timeframe_code)
    for b in bars:
        conn.execute("SELECT market.ensure_price_bar_partition(%s)", (b[0],))
        conn.execute("""
            INSERT INTO market.price_bar (instrument_id, timeframe_id, ts, open, high, low, close, volume, data_import_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""", (iid, tid, *b, import_id))
    return import_id


def make_profile(conn, name: str) -> int:
    return conn.execute("INSERT INTO app.user_profile (name) VALUES (%s) RETURNING id", (name,)).fetchone()[0]

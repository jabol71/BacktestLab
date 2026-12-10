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


def make_layout(conn, name: str = "NQ 5m", profile: str = "default", symbol: str = "NQ",
                timeframe_code: str = "5m") -> int:
    return conn.execute("""
        INSERT INTO chart.chart_layout (user_profile_id, name, instrument_id, timeframe_id)
        SELECT p.id, %s, i.id, t.id
        FROM app.user_profile p, market.instrument i, market.timeframe t
        WHERE p.name = %s AND i.symbol = %s AND t.code = %s
        RETURNING id""", (name, profile, symbol, timeframe_code)).fetchone()[0]


def add_indicator(conn, layout_id: int, code: str, color: str = "#2962FF") -> int:
    return conn.execute("""
        INSERT INTO chart.chart_indicator (chart_layout_id, indicator_id, color)
        SELECT %s, id, %s FROM chart.indicator WHERE code = %s
        RETURNING id""", (layout_id, color, code)).fetchone()[0]


def set_param(conn, chart_indicator_id: int, name: str, value: str) -> None:
    conn.execute("""
        INSERT INTO chart.chart_indicator_param (chart_indicator_id, indicator_parameter_id, indicator_id, value)
        SELECT ci.id, p.id, ci.indicator_id, %s
        FROM chart.chart_indicator ci
        JOIN chart.indicator_parameter p ON p.indicator_id = ci.indicator_id
        WHERE ci.id = %s AND p.name = %s""", (value, chart_indicator_id, name))

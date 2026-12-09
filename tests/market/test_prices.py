from decimal import Decimal

import pytest
from psycopg import errors

from tests.factories import bar, insert_bars, instrument_id, make_import, timeframe_id

UPSERT = """
    INSERT INTO market.price_bar (instrument_id, timeframe_id, ts, open, high, low, close, volume, data_import_id)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (instrument_id, timeframe_id, ts) DO UPDATE
    SET open = EXCLUDED.open, high = EXCLUDED.high, low = EXCLUDED.low, close = EXCLUDED.close,
        volume = EXCLUDED.volume, data_import_id = EXCLUDED.data_import_id"""


def test_bar_rejects_high_below_close(conn):
    with pytest.raises(errors.CheckViolation), conn.transaction():
        insert_bars(conn, "NQ", "1m", [bar("2026-03-02T14:30+00:00", 100, 101, 99, 102)])


def test_bar_without_partition_is_rejected(conn):
    imp = make_import(conn, "NQ", "1m")
    with pytest.raises(errors.CheckViolation), conn.transaction():
        conn.execute(UPSERT, (instrument_id(conn, "NQ"), timeframe_id(conn, "1m"),
                              *bar("1990-01-02T14:30+00:00", 1, 1, 1, 1), imp))


def test_partitions_split_at_year_boundary(conn):
    insert_bars(conn, "NQ", "1h", [bar("2031-12-31T23:00+00:00", 1, 2, 1, 2),
                                   bar("2032-01-01T00:00+00:00", 2, 3, 2, 3)])
    conn.execute("SELECT market.ensure_price_bar_partition('2032-06-01 00:00+00')")  # drugi raz: bez błędu
    rows = conn.execute("""SELECT tableoid::regclass::text FROM market.price_bar
                           WHERE instrument_id = %s ORDER BY ts""", (instrument_id(conn, "NQ"),)).fetchall()
    assert [r[0] for r in rows] == ["market.price_bar_y2031", "market.price_bar_y2032"]


def test_reimport_overwrites_overlapping_bars(conn):
    insert_bars(conn, "NQ", "1m", [bar("2026-03-02T14:30+00:00", 100, 101, 99, 100.5)])
    second = make_import(conn, "NQ", "1m")
    nq, m1 = instrument_id(conn, "NQ"), timeframe_id(conn, "1m")
    conn.execute(UPSERT, (nq, m1, *bar("2026-03-02T14:30+00:00", 100, 101, 99, 100.75, 10), second))
    rows = conn.execute("SELECT close, data_import_id FROM market.price_bar WHERE instrument_id = %s", (nq,)).fetchall()
    assert rows == [(Decimal("100.75"), second)]


def test_bar_must_belong_to_its_import(conn):
    imp = make_import(conn, "NQ", "1m")
    with pytest.raises(errors.ForeignKeyViolation), conn.transaction():
        insert_bars(conn, "ES", "1m", [bar("2026-03-02T14:30+00:00", 1, 1, 1, 1)], import_id=imp)


def test_import_requires_symbol_mapping(conn):
    with pytest.raises(errors.ForeignKeyViolation), conn.transaction():
        make_import(conn, "NQ", "1m", source="CSV")


def test_instrument_with_bars_cannot_be_deleted(conn):
    insert_bars(conn, "MNQ", "1m", [bar("2026-03-02T14:30+00:00", 1, 1, 1, 1)])
    with pytest.raises(errors.ForeignKeyViolation), conn.transaction():
        conn.execute("DELETE FROM market.instrument WHERE symbol = 'MNQ'")


def test_foreign_key_indexes_exist(conn):
    names = {r[0] for r in conn.execute("SELECT indexname FROM pg_indexes WHERE schemaname = 'market'")}
    assert {"ix_data_import_instrument_timeframe", "ix_price_bar_data_import"} <= names
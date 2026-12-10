from decimal import Decimal as D

from tests.factories import bar, insert_bars, instrument_id, timeframe_id, ts


def aggregate(conn, symbol, tf, target, start, end, tz="UTC", origin="2000-01-03 00:00"):
    return conn.execute(
        """SELECT ts, open, high, low, close, volume FROM market.aggregate_bars(
               %s, %s::smallint, %s::interval, %s, %s, %s, %s::timestamp)""",
        (instrument_id(conn, symbol), timeframe_id(conn, tf), target, ts(start), ts(end), tz, origin)).fetchall()


def test_one_minute_bars_roll_up_to_five_minutes(conn):
    insert_bars(conn, "NQ", "1m", [
        bar("2026-03-02T14:30+00:00", 100, 102, 99, 101, 10),
        bar("2026-03-02T14:31+00:00", 101, 105, 100, 104, 20),
        bar("2026-03-02T14:34+00:00", 104, 104, 98, 99, 30),
        bar("2026-03-02T14:35+00:00", 99, 100, 97, 98, 5),
    ])
    rows = aggregate(conn, "NQ", "1m", "5 minutes", "2026-03-02T14:00+00:00", "2026-03-02T15:00+00:00")
    assert rows == [
        (ts("2026-03-02T14:30+00:00"), D(100), D(105), D(98), D(99), D(60)),
        (ts("2026-03-02T14:35+00:00"), D(99), D(100), D(97), D(98), D(5)),
    ]


def test_gaps_do_not_create_empty_bars(conn):
    insert_bars(conn, "NQ", "1m", [bar("2026-03-02T14:30+00:00", 1, 1, 1, 1),
                                   bar("2026-03-02T14:50+00:00", 2, 2, 2, 2)])
    rows = aggregate(conn, "NQ", "1m", "5 minutes", "2026-03-02T14:00+00:00", "2026-03-02T15:00+00:00")
    assert [r[0] for r in rows] == [ts("2026-03-02T14:30+00:00"), ts("2026-03-02T14:50+00:00")]


def test_range_end_is_exclusive(conn):
    insert_bars(conn, "NQ", "1m", [bar("2026-03-02T14:30+00:00", 1, 1, 1, 1),
                                   bar("2026-03-02T14:35+00:00", 2, 2, 2, 2)])
    rows = aggregate(conn, "NQ", "1m", "5 minutes", "2026-03-02T14:30+00:00", "2026-03-02T14:35+00:00")
    assert [r[0] for r in rows] == [ts("2026-03-02T14:30+00:00")]


def test_daily_bars_follow_cme_trading_day_across_dst(conn):
    # 1 listopada 2026 USA cofa zegar: CDT (UTC-5) -> CST (UTC-6). Dzień handlowy CME startuje o 17:00 Chicago.
    insert_bars(conn, "NQ", "1h", [
        bar("2026-10-29T21:00+00:00", 1, 1, 1, 1),  # 16:00 CDT: końcówka dnia od 28.10 17:00
        bar("2026-10-29T22:00+00:00", 2, 2, 2, 2),  # 17:00 CDT: nowy dzień handlowy
        bar("2026-11-02T22:00+00:00", 3, 3, 3, 3),  # 16:00 CST: końcówka dnia od 01.11 17:00
        bar("2026-11-02T23:00+00:00", 4, 4, 4, 4),  # 17:00 CST: nowy dzień handlowy
    ])
    rows = aggregate(conn, "NQ", "1h", "1 day", "2026-10-01T00:00+00:00", "2026-12-01T00:00+00:00",
                     tz="America/Chicago", origin="2000-01-02 17:00")
    assert [r[0] for r in rows] == [ts("2026-10-28T22:00+00:00"), ts("2026-10-29T22:00+00:00"),
                                    ts("2026-11-01T23:00+00:00"), ts("2026-11-02T23:00+00:00")]
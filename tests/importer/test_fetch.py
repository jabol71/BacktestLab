from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pandas as pd
import pytest

from backtest_app.importer.fetch import YF_INTERVALS, chunk_range, earliest_start, fetch_yfinance, frame_to_bars

UTC = timezone.utc
NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)


def frame(rows, tz="America/New_York"):
    """DataFrame w kształcie, jaki zwraca yf.Ticker(...).history(auto_adjust=False, actions=False)."""
    index = pd.DatetimeIndex([r[0] for r in rows], tz=tz, name="Datetime")
    return pd.DataFrame([r[1:] for r in rows], index=index,
                        columns=["Open", "High", "Low", "Close", "Adj Close", "Volume"])


def test_interval_mapping():
    assert YF_INTERVALS == {"1m": "1m", "5m": "5m", "15m": "15m", "30m": "30m", "1h": "1h", "1d": "1d", "1w": "1wk"}


@pytest.mark.parametrize("code,days", [("1m", 29), ("5m", 59), ("15m", 59), ("30m", 59), ("1h", 729)])
def test_intraday_history_is_limited(code, days):
    assert earliest_start(code, NOW) == NOW - timedelta(days=days)


@pytest.mark.parametrize("code", ["1d", "1w"])
def test_daily_and_weekly_have_full_history(code):
    assert earliest_start(code, NOW) is None


def test_one_minute_range_is_split_into_7_day_chunks():
    start = NOW - timedelta(days=29)
    chunks = chunk_range("1m", start, NOW)
    assert len(chunks) == 5
    assert chunks[0] == (start, start + timedelta(days=7))
    assert chunks[-1][1] == NOW
    assert all(prev_end == next_start for (_, prev_end), (next_start, _) in zip(chunks, chunks[1:]))


def test_other_intervals_use_a_single_request():
    start = NOW - timedelta(days=729)
    assert chunk_range("1h", start, NOW) == [(start, NOW)]


def test_frame_to_bars_converts_to_utc_and_decimal():
    df = frame([("2026-12-06 18:00", 27011.0, 27120.0, 26990.25, 27066.25, 27066.25, 10613)])
    assert frame_to_bars(df) == [(datetime(2026, 12, 6, 23, 0, tzinfo=UTC), Decimal("27011"), Decimal("27120"),
                                  Decimal("26990.25"), Decimal("27066.25"), Decimal("10613"))]


def test_frame_to_bars_uses_close_not_adjusted_close():
    df = frame([("2026-12-07 00:00", 100.0, 101.0, 99.0, 100.5, 98.0, 0)])
    assert frame_to_bars(df)[0][4] == Decimal("100.5")


def test_frame_to_bars_drops_rows_with_missing_values():
    df = frame([("2026-12-06 18:00", 1.0, 2.0, 0.5, 1.5, 1.5, 10),
                ("2026-12-06 19:00", float("nan"), 2.0, 0.5, 1.5, 1.5, 10)])
    assert [b[0] for b in frame_to_bars(df)] == [datetime(2026, 12, 6, 23, 0, tzinfo=UTC)]


def test_empty_frame_gives_no_bars():
    assert frame_to_bars(frame([])) == []


@pytest.mark.network
def test_fetch_real_nq_hourly_bars():
    end = datetime.now(UTC)
    start = end - timedelta(days=5)
    bars = fetch_yfinance("NQ=F", "1h", start, end)
    assert len(bars) > 10
    assert all(start - timedelta(hours=1) <= b[0] < end and b[0].utcoffset() == timedelta(0) for b in bars)

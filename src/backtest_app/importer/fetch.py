from datetime import datetime, timedelta
from decimal import Decimal

import pandas as pd
import yfinance as yf

from backtest_app.importer.bars import Bar

YF_INTERVALS = {"1m": "1m", "5m": "5m", "15m": "15m", "30m": "30m", "1h": "1h", "1d": "1d", "1w": "1wk"}
MAX_HISTORY = {"1m": timedelta(days=29), "5m": timedelta(days=59), "15m": timedelta(days=59), "30m": timedelta(days=59),
               "1h": timedelta(days=729)}
CHUNK = {"1m": timedelta(days=7)}
COLUMNS = ["Open", "High", "Low", "Close", "Volume"]


def earliest_start(timeframe_code: str, now: datetime) -> datetime | None:
    """Najwcześniejszy moment, od którego yfinance udostępnia dany interwał; None = pełna historia."""
    limit = MAX_HISTORY.get(timeframe_code)
    if limit is None:
        return None
    return now - limit


def chunk_range(timeframe_code: str, start: datetime, end: datetime) -> list[tuple[datetime, datetime]]:
    """Dzieli [start, end) na stykające się paczki, jeśli yfinance ma limit długości jednego zapytania."""
    size = CHUNK.get(timeframe_code)
    if size is None:
        return [(start, end)]

    chunks = []
    current = start
    while current < end:
        chunk_end = min(current + size, end)
        chunks.append((current, chunk_end))
        current = chunk_end
    return chunks


def frame_to_bars(df: pd.DataFrame) -> list[Bar]:
    """DataFrame z yfinance -> lista świec (ts UTC, open, high, low, close, volume) jako Decimal."""
    df = df.dropna(subset=COLUMNS)
    bars = []
    for ts, row in df.iterrows():
        utc_ts = ts.tz_convert("UTC").to_pydatetime()
        bars.append((utc_ts, *(Decimal(str(row[col])) for col in COLUMNS)))
    return bars


def fetch_yfinance(ticker: str, timeframe_code: str, start: datetime, end: datetime) -> list[Bar]:
    yfticker = yf.Ticker(ticker)
    all_bars = []
    for chunk_start, chunk_end in chunk_range(timeframe_code, start, end):
        df = yfticker.history(start=chunk_start, end=chunk_end, interval=YF_INTERVALS[timeframe_code],
                              auto_adjust=False, actions=False)
        all_bars.extend(frame_to_bars(df))
    return all_bars

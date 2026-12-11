from dataclasses import dataclass
from datetime import datetime

from backtest_app.importer.bars import Fetcher


@dataclass
class ImportResult:
    import_id: int
    status: str
    rows_inserted: int
    rows_rejected: int
    error: str | None = None


def last_bar_ts(conn, symbol: str, timeframe_code: str) -> datetime | None:
    row = conn.execute("""SELECT last_ts FROM market.v_data_coverage
                          WHERE symbol = %s AND timeframe_code = %s""", (symbol, timeframe_code)).fetchone()
    return row[0] if row else None


def run_import(conn, symbol: str, timeframe_code: str, start: datetime, end: datetime,
               fetch: Fetcher) -> ImportResult:
    # 1. Odczyt poza transakcją: nazwy -> id i ticker yfinance
    row = conn.execute("""SELECT i.id, t.id, m.external_symbol, s.id
                          FROM market.instrument i
                          JOIN market.instrument_source_symbol m ON m.instrument_id = i.id
                          JOIN market.data_source s ON s.id = m.data_source_id AND s.name = 'yfinance'
                          CROSS JOIN market.timeframe t
                          WHERE i.symbol = %s AND t.code = %s""", (symbol, timeframe_code)).fetchone()
    if row is None:
        raise ValueError(f"Brak instrumentu {symbol} w yfinance albo interwału {timeframe_code}")
    instrument_id, timeframe_id, ticker, source_id = row

    # 2. Transakcja A: ślad, że import się zaczął
    with conn.transaction():
        import_id = conn.execute("""
            INSERT INTO market.data_import (instrument_id, data_source_id, timeframe_id, range_from, range_to,
                                            status, started_at)
            VALUES (%s, %s, %s, %s, %s, 'running', now())
            RETURNING id""", (instrument_id, source_id, timeframe_id, start, end)).fetchone()[0]

    try:
        bars = fetch(ticker, timeframe_code, start, end)

        # 3. Transakcja B: wszystko albo nic
        with conn.transaction():
            conn.execute("""
                CREATE TEMP TABLE staging_bar (
                    seq bigint GENERATED ALWAYS AS IDENTITY,
                    ts timestamptz, open numeric, high numeric, low numeric, close numeric, volume numeric
                )""")

            with conn.cursor().copy("COPY staging_bar (ts, open, high, low, close, volume) FROM STDIN") as copy:
                for bar in bars:
                    copy.write_row(bar)

            conn.execute("""
                SELECT market.ensure_price_bar_partition(y)
                FROM (SELECT DISTINCT date_trunc('year', ts, 'UTC') AS y FROM staging_bar) s""")

            inserted = conn.execute("""
                INSERT INTO market.price_bar (instrument_id, timeframe_id, ts, open, high, low, close, volume,
                                              data_import_id)
                SELECT %s, %s, ts, open, high, low, close, volume, %s
                FROM staging_bar
                ON CONFLICT (instrument_id, timeframe_id, ts) DO UPDATE
                SET open = EXCLUDED.open, high = EXCLUDED.high, low = EXCLUDED.low, close = EXCLUDED.close,
                    volume = EXCLUDED.volume, data_import_id = EXCLUDED.data_import_id""",
                (instrument_id, timeframe_id, import_id)).rowcount

            conn.execute("DROP TABLE staging_bar")

            conn.execute("""
                UPDATE market.data_import
                SET status = 'success', rows_inserted = %s, finished_at = now()
                WHERE id = %s""", (inserted, import_id))

        return ImportResult(import_id, "success", inserted, 0)

    except BaseException as exc:
        # 4. Transakcja C: zapis porażki (B została już wycofana)
        with conn.transaction():
            conn.execute("""
                UPDATE market.data_import
                SET status = 'failed', error_message = %s, finished_at = now()
                WHERE id = %s""", (str(exc), import_id))
        if not isinstance(exc, Exception):
            raise
        return ImportResult(import_id, "failed", 0, 0, str(exc))

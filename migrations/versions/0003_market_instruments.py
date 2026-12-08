"""market instruments

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-08 02:01:47.621525

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0003'
down_revision: Union[str, Sequence[str], None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE market.instrument (
            id               BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            symbol           VARCHAR(32) NOT NULL,
            name             VARCHAR(128) NOT NULL,
            asset_class_id   SMALLINT NOT NULL REFERENCES market.asset_class (id),
            exchange_id      SMALLINT NOT NULL REFERENCES market.exchange (id),
            trading_hours_id SMALLINT NOT NULL REFERENCES market.trading_hours (id),
            currency         CHAR(3) NOT NULL,
            tick_size        NUMERIC(18,8) NOT NULL CHECK (tick_size > 0),
            point_value      NUMERIC(18,8) NOT NULL CHECK (point_value > 0),
            is_active        BOOLEAN NOT NULL DEFAULT true,
            created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
            UNIQUE (exchange_id, symbol)
        )
    """)

    op.execute("""
        CREATE TABLE market.instrument_source_symbol (
            instrument_id   BIGINT NOT NULL REFERENCES market.instrument (id),
            data_source_id  SMALLINT NOT NULL REFERENCES market.data_source (id),
            external_symbol VARCHAR(64) NOT NULL,
            PRIMARY KEY (instrument_id, data_source_id),
            UNIQUE (data_source_id, external_symbol)
        )
    """)

    op.execute("""
        INSERT INTO market.instrument
            (symbol, name, asset_class_id, exchange_id, trading_hours_id, currency, tick_size, point_value)
        SELECT v.symbol, v.name, a.id, e.id, h.id, 'USD', v.tick_size, v.point_value
        FROM (VALUES
            ('NQ',      'E-mini Nasdaq-100',       'FUTURE', 'CME',     'CME Equity Index', 0.25, 20),
            ('MNQ',     'Micro E-mini Nasdaq-100', 'FUTURE', 'CME',     'CME Equity Index', 0.25, 2),
            ('ES',      'E-mini S&P 500',          'FUTURE', 'CME',     'CME Equity Index', 0.25, 50),
            ('MES',     'Micro E-mini S&P 500',    'FUTURE', 'CME',     'CME Equity Index', 0.25, 5),
            ('SPY',     'SPDR S&P 500 ETF Trust',  'ETF',    'NYSE',    'US Equities',      0.01, 1),
            ('QQQ',     'Invesco QQQ Trust',       'ETF',    'NASDAQ',  'US Equities',      0.01, 1),
            ('BTC-USD', 'Bitcoin / US Dollar',     'CRYPTO', 'BINANCE', 'Crypto 24/7',      0.01, 1)
        ) AS v(symbol, name, asset_class, exchange, trading_hours, tick_size, point_value)
        JOIN market.asset_class   a ON a.code = v.asset_class
        JOIN market.exchange      e ON e.code = v.exchange
        JOIN market.trading_hours h ON h.name = v.trading_hours
    """)

    op.execute("""
        INSERT INTO market.instrument_source_symbol (instrument_id, data_source_id, external_symbol)
        SELECT i.id, s.id, v.external_symbol
        FROM (VALUES
            ('NQ',      'NQ=F'),
            ('MNQ',     'MNQ=F'),
            ('ES',      'ES=F'),
            ('MES',     'MES=F'),
            ('SPY',     'SPY'),
            ('QQQ',     'QQQ'),
            ('BTC-USD', 'BTC-USD')
        ) AS v(symbol, external_symbol)
        JOIN market.instrument  i ON i.symbol = v.symbol
        JOIN market.data_source s ON s.name = 'yfinance'
    """)


def downgrade() -> None:
    op.execute("DROP TABLE market.instrument_source_symbol")
    op.execute("DROP TABLE market.instrument")

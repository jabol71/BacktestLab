"""market dictionaries

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-07 21:35:25.180585

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0002'
down_revision: Union[str, Sequence[str], None] = '0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE market.asset_class (
            id   SMALLINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            code VARCHAR(16) NOT NULL UNIQUE,
            name VARCHAR(64) NOT NULL
        )
    """)

    op.execute("""
        CREATE TABLE market.exchange(
            id SMALLINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            code VARCHAR(16) NOT NULL UNIQUE,
            name VARCHAR(128) NOT NULL,
            country CHAR(2)
        )
    """)

    op.execute("""
        CREATE TABLE market.trading_hours (
            id SMALLINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            name VARCHAR(64) NOT NULL UNIQUE,
            timezone VARCHAR(64) NOT NULL
        )
    """)

    op.execute("""
        CREATE TABLE market.trading_session (
            id SMALLINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            trading_hours_id SMALLINT NOT NULL
            REFERENCES market.trading_hours (id) ON DELETE CASCADE,
            session_type VARCHAR(8) NOT NULL CHECK (session_type IN ('RTH', 'ETH')),
            start_time TIME NOT NULL,
            end_time TIME NOT NULL,
            UNIQUE (trading_hours_id, session_type)

        )
    """)
    

    op.execute("""
        CREATE TABLE market.data_source(
            id SMALLINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            name VARCHAR(32) NOT NULL UNIQUE,
            kind VARCHAR(8) NOT NULL CHECK (kind IN ('API', 'FILE'))
        )
    """)

    op.execute("""
        CREATE TABLE market.timeframe(
            id SMALLINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            code VARCHAR(8) NOT NULL UNIQUE,
            duration INTERVAL NOT NULL UNIQUE CHECK (duration > interval '0')    
        )
    
    """)

    op.execute("""
        INSERT INTO market.asset_class (code,name) VALUES
            ('STOCK', 'Akcje'),
            ('ETF', 'ETF'),
            ('CRYPTO', 'Kryptowaluty'),
            ('FUTURE', 'Kontrakty terminowe'),
            ('INDEX', 'Indeksy')
    """)

    op.execute("""
        INSERT INTO market.exchange (code,name,country) VALUES
            ('CME', 'Chicago Mercantile Exchange', 'US'),
            ('NASDAQ', 'Nasdaq', 'US'),
            ('NYSE', 'New York Stock Exchange', 'US'),
            ('BINANCE', 'Binance', NULL)
    """)

    op.execute("""
        INSERT INTO market.trading_hours (name,timezone) VALUES
            ('CME Equity Index', 'America/Chicago'),
            ('US Equities', 'America/New_York'),
            ('Crypto 24/7', 'UTC')
    """)

    op.execute("""
            INSERT INTO market.trading_session (trading_hours_id, session_type, start_time, end_time)
            SELECT h.id, v.session_type, v.start_time::time, v.end_time::time
            FROM (VALUES
                ('CME Equity Index', 'RTH', '08:30', '15:00'),
                ('CME Equity Index', 'ETH', '17:00', '16:00'),
                ('US Equities', 'RTH', '09:30', '16:00'),
                ('US Equities', 'ETH', '04:00', '20:00')
            ) AS v(hours_name, session_type, start_time, end_time)
            JOIN market.trading_hours h ON h.name = v.hours_name
    """)

    op.execute("""
        INSERT INTO market.data_source (name,kind) VALUES
            ('yfinance', 'API'),
            ('CSV', 'FILE')
    """)

    op.execute("""
        INSERT INTO market.timeframe (code,duration) VALUES
            ('1m', interval '1 minute'),
            ('5m', interval '5 minutes'),
            ('15m', interval '15 minutes'),
            ('30m', interval '30 minutes'),
            ('1h', interval '1 hour'),
            ('4h', interval '4 hours'),
            ('1d', interval '1 day'),
            ('1w', interval '1 week')
    """)

def downgrade() -> None:
    op.execute("""
        DROP TABLE market.timeframe;
        DROP TABLE market.data_source;
        DROP TABLE market.trading_session;
        DROP TABLE market.trading_hours;
        DROP TABLE market.exchange;
        DROP TABLE market.asset_class;
    """)

"""chart schema

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-10 11:15:31.128011

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0008'
down_revision: Union[str, Sequence[str], None] = '0007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE chart.indicator (
            id          SMALLINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            code        VARCHAR(16) NOT NULL UNIQUE,
            name        VARCHAR(64) NOT NULL,
            category    VARCHAR(16) NOT NULL CHECK (category IN ('trend', 'momentum', 'volatility', 'volume')),
            display     VARCHAR(8) NOT NULL CHECK (display IN ('overlay', 'pane')),
            description TEXT
        )
    """)

    op.execute("""
        CREATE TABLE chart.indicator_parameter (
            id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            indicator_id  SMALLINT NOT NULL REFERENCES chart.indicator (id),
            name          VARCHAR(32) NOT NULL,
            data_type     VARCHAR(8) NOT NULL CHECK (data_type IN ('int', 'float', 'bool', 'text')),
            default_value TEXT NOT NULL,
            min_value     NUMERIC,
            max_value     NUMERIC,
            CHECK (min_value <= max_value),
            UNIQUE (indicator_id, name),
            UNIQUE (id, indicator_id)
        )
    """)

    op.execute("""
        CREATE TABLE chart.chart_layout (
            id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            user_profile_id BIGINT NOT NULL REFERENCES app.user_profile (id) ON DELETE CASCADE,
            name            VARCHAR(64) NOT NULL,
            instrument_id   BIGINT NOT NULL REFERENCES market.instrument (id),
            timeframe_id    SMALLINT NOT NULL REFERENCES market.timeframe (id),
            chart_type      VARCHAR(8) NOT NULL DEFAULT 'candle' CHECK (chart_type IN ('candle', 'line', 'ohlc')),
            created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
            UNIQUE (user_profile_id, name)
        )
    """)

    op.execute("""
        CREATE TABLE chart.chart_indicator (
            id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            chart_layout_id BIGINT NOT NULL REFERENCES chart.chart_layout (id) ON DELETE CASCADE,
            indicator_id    SMALLINT NOT NULL REFERENCES chart.indicator (id),
            color           CHAR(7) NOT NULL CHECK (color ~ '^#[0-9A-Fa-f]{6}$'),
            line_width      SMALLINT NOT NULL DEFAULT 1 CHECK (line_width BETWEEN 1 AND 5),
            sort_order      SMALLINT NOT NULL DEFAULT 0,
            is_visible      BOOLEAN NOT NULL DEFAULT true,
            UNIQUE (id, indicator_id)
        )
    """)

    op.execute("""
        CREATE TABLE chart.chart_indicator_param (
            chart_indicator_id     BIGINT NOT NULL,
            indicator_parameter_id BIGINT NOT NULL,
            indicator_id           SMALLINT NOT NULL,
            value                  TEXT NOT NULL,
            PRIMARY KEY (chart_indicator_id, indicator_parameter_id),
            FOREIGN KEY (chart_indicator_id, indicator_id)
                REFERENCES chart.chart_indicator (id, indicator_id) ON DELETE CASCADE,
            FOREIGN KEY (indicator_parameter_id, indicator_id)
                REFERENCES chart.indicator_parameter (id, indicator_id)
        )
    """)

    op.execute("CREATE INDEX ix_chart_layout_instrument ON chart.chart_layout (instrument_id)")

    op.execute("""
        INSERT INTO chart.indicator (code, name, category, display) VALUES
            ('SMA',    'Simple Moving Average',                 'trend',      'overlay'),
            ('EMA',    'Exponential Moving Average',            'trend',      'overlay'),
            ('RSI',    'Relative Strength Index',               'momentum',   'pane'),
            ('MACD',   'Moving Average Convergence Divergence', 'momentum',   'pane'),
            ('BBANDS', 'Bollinger Bands',                       'volatility', 'overlay'),
            ('ATR',    'Average True Range',                    'volatility', 'pane'),
            ('VWAP',   'Volume Weighted Average Price',         'volume',     'overlay')
    """)

    op.execute("""
        INSERT INTO chart.indicator_parameter (indicator_id, name, data_type, default_value, min_value, max_value)
        SELECT i.id, v.name, v.data_type, v.default_value, v.min_value, v.max_value
        FROM (VALUES
            ('SMA',    'period',  'int',   '20',  1,   1000),
            ('EMA',    'period',  'int',   '20',  1,   1000),
            ('RSI',    'period',  'int',   '14',  2,   100),
            ('MACD',   'fast',    'int',   '12',  1,   200),
            ('MACD',   'slow',    'int',   '26',  1,   500),
            ('MACD',   'signal',  'int',   '9',   1,   200),
            ('BBANDS', 'period',  'int',   '20',  2,   500),
            ('BBANDS', 'std_dev', 'float', '2.0', 0.1, 5),
            ('ATR',    'period',  'int',   '14',  1,   500)
        ) AS v(indicator_code, name, data_type, default_value, min_value, max_value)
        JOIN chart.indicator i ON i.code = v.indicator_code
    """)


def downgrade() -> None:
    op.execute("DROP TABLE chart.chart_indicator_param")
    op.execute("DROP TABLE chart.chart_indicator")
    op.execute("DROP TABLE chart.chart_layout")
    op.execute("DROP TABLE chart.indicator_parameter")
    op.execute("DROP TABLE chart.indicator")

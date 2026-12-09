"""market prices

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-09 00:20:52.762654

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0004'
down_revision: Union[str, Sequence[str], None] = '0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE market.data_import (
            id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            instrument_id  BIGINT NOT NULL,
            data_source_id SMALLINT NOT NULL,
            timeframe_id   SMALLINT NOT NULL REFERENCES market.timeframe (id),
            range_from     TIMESTAMPTZ NOT NULL,
            range_to       TIMESTAMPTZ NOT NULL,
            status         VARCHAR(16) NOT NULL DEFAULT 'pending'
                           CHECK (status IN ('pending', 'running', 'success', 'failed')),
            rows_inserted  INTEGER CHECK (rows_inserted >= 0),
            error_message  TEXT,
            started_at     TIMESTAMPTZ,
            finished_at    TIMESTAMPTZ,
            CHECK (range_from < range_to),
            FOREIGN KEY (instrument_id, data_source_id)
                REFERENCES market.instrument_source_symbol (instrument_id, data_source_id),
            UNIQUE (id, instrument_id, timeframe_id)
        )
    """)

    op.execute("""
        CREATE TABLE market.price_bar (
            instrument_id  BIGINT NOT NULL REFERENCES market.instrument (id),
            timeframe_id   SMALLINT NOT NULL REFERENCES market.timeframe (id),
            ts             TIMESTAMPTZ NOT NULL,
            open           NUMERIC(18,8) NOT NULL,
            high           NUMERIC(18,8) NOT NULL,
            low            NUMERIC(18,8) NOT NULL,
            close          NUMERIC(18,8) NOT NULL,
            volume         NUMERIC(24,8) NOT NULL CHECK (volume >= 0),
            data_import_id BIGINT NOT NULL,
            PRIMARY KEY (instrument_id, timeframe_id, ts),
            CHECK (high >= GREATEST(open, close)),
            CHECK (low <= LEAST(open, close)),
            CHECK (high >= low),
            FOREIGN KEY (data_import_id, instrument_id, timeframe_id)
                REFERENCES market.data_import (id, instrument_id, timeframe_id)
        ) PARTITION BY RANGE (ts)
    """)

    op.execute("CREATE INDEX ix_data_import_instrument_timeframe ON market.data_import (instrument_id, timeframe_id)")
    op.execute("CREATE INDEX ix_price_bar_data_import ON market.price_bar (data_import_id)")

    op.execute("""
        CREATE FUNCTION market.ensure_price_bar_partition(p_ts timestamptz) RETURNS void
        LANGUAGE plpgsql AS $$
        DECLARE
            v_year int         := extract(year FROM p_ts AT TIME ZONE 'UTC');
            v_from timestamptz := make_timestamptz(v_year, 1, 1, 0, 0, 0, 'UTC');
            v_to   timestamptz := make_timestamptz(v_year + 1, 1, 1, 0, 0, 0, 'UTC');
        BEGIN
            EXECUTE format(
                'CREATE TABLE IF NOT EXISTS market.%I PARTITION OF market.price_bar FOR VALUES FROM (%L) TO (%L)',
                'price_bar_y' || v_year, v_from, v_to
            );
        END;
        $$
    """)


def downgrade() -> None:
    op.execute("DROP FUNCTION market.ensure_price_bar_partition")
    op.execute("DROP TABLE market.price_bar")
    op.execute("DROP TABLE market.data_import")

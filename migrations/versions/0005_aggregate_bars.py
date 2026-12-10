"""aggregate bars

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-09 15:33:27.684421

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0005'
down_revision: Union[str, Sequence[str], None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION market.aggregate_bars(
            p_instrument_id bigint,
            p_timeframe_id  smallint,
            p_target        interval,
            p_from          timestamptz,
            p_to            timestamptz,
            p_timezone      text      DEFAULT 'UTC',
            p_origin        timestamp DEFAULT '2000-01-03 00:00'
            ) RETURNS TABLE (ts timestamptz, open numeric, high numeric, low numeric, close numeric, volume numeric)
        LANGUAGE sql STABLE AS $$
            SELECT date_bin(p_target, b.ts AT TIME ZONE p_timezone, p_origin) AT TIME ZONE p_timezone AS ts,
                   (array_agg(b.open  ORDER BY b.ts))[1]      AS open,
                   max(b.high)                                AS high,
                   min(b.low)                                 AS low,
                   (array_agg(b.close ORDER BY b.ts DESC))[1] AS close,
                   sum(b.volume)                              AS volume
            FROM market.price_bar b
            WHERE b.instrument_id = p_instrument_id
              AND b.timeframe_id = p_timeframe_id
              AND b.ts >= p_from
              AND b.ts < p_to
            GROUP BY 1
            ORDER BY 1
        $$
    """)


def downgrade() -> None:
    op.execute("DROP FUNCTION market.aggregate_bars(bigint, smallint, interval, timestamptz, timestamptz, text, timestamp)")

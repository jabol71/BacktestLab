"""v data coverage

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-10 01:55:26.340546

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0006'
down_revision: Union[str, Sequence[str], None] = '0005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE VIEW market.v_data_coverage AS
        SELECT last.instrument_id,
               i.symbol,
               t.code            AS timeframe_code,
               stats.first_ts,
               stats.last_ts,
               stats.bar_count,
               last.status       AS last_import_status,
               last.finished_at  AS last_import_finished_at
        FROM (
            SELECT DISTINCT ON (instrument_id, timeframe_id)
                   instrument_id, timeframe_id, status, finished_at
            FROM market.data_import
            ORDER BY instrument_id, timeframe_id, id DESC
        ) last
        JOIN market.instrument i ON i.id = last.instrument_id
        JOIN market.timeframe  t ON t.id = last.timeframe_id
        LEFT JOIN LATERAL (
            SELECT min(b.ts) AS first_ts, max(b.ts) AS last_ts, count(*) AS bar_count
            FROM market.price_bar b
            WHERE b.instrument_id = last.instrument_id
              AND b.timeframe_id = last.timeframe_id
        ) stats ON true
    """)


def downgrade() -> None:
    op.execute("DROP VIEW market.v_data_coverage")

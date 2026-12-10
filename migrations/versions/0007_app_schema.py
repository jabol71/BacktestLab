"""app schema

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-10 02:03:50.438650

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0007'
down_revision: Union[str, Sequence[str], None] = '0006'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE app.user_profile (
            id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            name                    VARCHAR(64) NOT NULL UNIQUE,
            display_timezone        VARCHAR(64) NOT NULL DEFAULT 'UTC',
            theme                   VARCHAR(8) NOT NULL DEFAULT 'dark' CHECK (theme IN ('dark', 'light')),
            default_timeframe_id    SMALLINT REFERENCES market.timeframe (id) ON DELETE SET NULL,
            default_initial_capital NUMERIC(18,4) NOT NULL DEFAULT 50000 CHECK (default_initial_capital > 0),
            created_at              TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)

    op.execute("""
        CREATE TABLE app.watchlist (
            id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            user_profile_id BIGINT NOT NULL REFERENCES app.user_profile (id) ON DELETE CASCADE,
            name            VARCHAR(64) NOT NULL,
            created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
            UNIQUE (user_profile_id, name)
        )
    """)

    op.execute("""
        CREATE TABLE app.watchlist_item (
            watchlist_id  BIGINT NOT NULL REFERENCES app.watchlist (id) ON DELETE CASCADE,
            instrument_id BIGINT NOT NULL REFERENCES market.instrument (id),
            position      SMALLINT NOT NULL DEFAULT 0,
            added_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
            PRIMARY KEY (watchlist_id, instrument_id)
        )
    """)

    op.execute("CREATE INDEX ix_watchlist_item_instrument ON app.watchlist_item (instrument_id)")

    op.execute("INSERT INTO app.user_profile (name) VALUES ('default')")


def downgrade() -> None:
    op.execute("DROP TABLE app.watchlist_item")
    op.execute("DROP TABLE app.watchlist")
    op.execute("DROP TABLE app.user_profile")

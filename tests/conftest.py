import psycopg
import pytest
from alembic import command

from backtest_app import config
from tests.db_utils import alembic_config, create_database, drop_database

TEST_DB = "backtest_test"
SCRATCH_DB = "backtest_scratch"


@pytest.fixture(scope="session")
def test_db():
    create_database(TEST_DB)
    command.upgrade(alembic_config(TEST_DB), "head")
    return TEST_DB


@pytest.fixture
def conn(test_db):
    with psycopg.connect(config.conninfo(test_db)) as connection:
        yield connection
        connection.rollback()


@pytest.fixture
def scratch_db():
    create_database(SCRATCH_DB)
    yield SCRATCH_DB
    drop_database(SCRATCH_DB)
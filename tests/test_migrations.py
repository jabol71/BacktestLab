import psycopg
from alembic import command
from backtest_app import config
from tests.db_utils import alembic_config

STAGE1_SCHEMAS = {"market", "app", "chart"}

def schemas(dbname):
    with psycopg.connect(config.conninfo(dbname)) as c:
        return {r[0] for r in c.execute("SELECT schema_name FROM information_schema.schemata")}

def test_stage1_schemas_exist(test_db):
    assert STAGE1_SCHEMAS <= schemas(test_db)

def test_migrations_downgrade_and_upgrade_cleanly(scratch_db):
    cfg = alembic_config(scratch_db)
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    assert not STAGE1_SCHEMAS & schemas(scratch_db)
    command.upgrade(cfg, "head")
    assert STAGE1_SCHEMAS <= schemas(scratch_db)
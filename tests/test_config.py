import pytest
from backtest_app import config

ENV_VARS = ("POSTGRES_HOST", "POSTGRES_PORT", "POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB")

@pytest.fixture
def clean_env(monkeypatch):
    for var in ENV_VARS:
        monkeypatch.delenv(var, raising=False)
    return monkeypatch

def test_conninfo_uses_local_defaults(clean_env):
    assert config.conninfo() == "postgresql://backtest:backtest@localhost:5433/backtest"

def test_conninfo_reads_env_and_overrides_dbname(clean_env):
    clean_env.setenv("POSTGRES_HOST", "db")
    clean_env.setenv("POSTGRES_PORT", "5432")
    assert config.conninfo("backtest_test") == "postgresql://backtest:backtest@db:5432/backtest_test"

def test_sqlalchemy_url_uses_psycopg_driver(clean_env):
    assert config.sqlalchemy_url() == "postgresql+psycopg://backtest:backtest@localhost:5433/backtest"
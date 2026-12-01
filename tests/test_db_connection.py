import psycopg
from backtest_app import config

def test_postgres_17_is_reachable():
    with psycopg.connect(config.conninfo()) as conn:
        version = conn.execute("SHOW server_version").fetchone()[0]
    assert version.startswith("17")
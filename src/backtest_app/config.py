import os

def conninfo(dbname: str | None = None) -> str:
    """Adres połączenia psycopg, np. postgresql://backtest:backtest@localhost:5433/backtest"""
    host = os.environ.get("POSTGRES_HOST", "localhost")
    port = os.environ.get("POSTGRES_PORT", "5433")
    user = os.environ.get("POSTGRES_USER", "backtest")
    password = os.environ.get("POSTGRES_PASSWORD", "backtest")
    database = dbname or os.environ.get("POSTGRES_DB", "backtest")
    return f"postgresql://{user}:{password}@{host}:{port}/{database}"


def sqlalchemy_url(dbname: str | None = None) -> str:
    """To samo co conninfo, ale z prefiksem postgresql+psycopg:// (dla Alembic/SQLAlchemy)"""
    return conninfo(dbname).replace("postgresql://", "postgresql+psycopg://", 1)


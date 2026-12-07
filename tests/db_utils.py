from pathlib import Path

import psycopg
from alembic.config import Config
from psycopg import sql

from backtest_app import config

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def alembic_config(dbname: str) -> Config:
    cfg = Config(str(PROJECT_ROOT / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", config.sqlalchemy_url(dbname))
    return cfg


def create_database(name: str) -> None:
    with psycopg.connect(config.conninfo("postgres"), autocommit=True) as conn:
        conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))


def drop_database(name: str) -> None:
    with psycopg.connect(config.conninfo("postgres"), autocommit=True) as conn:
        conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))
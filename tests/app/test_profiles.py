from decimal import Decimal

import pytest
from psycopg import errors

from tests.factories import instrument_id, make_profile


def test_default_profile_exists(conn):
    row = conn.execute("""SELECT display_timezone, theme, default_initial_capital
                          FROM app.user_profile WHERE name = 'default'""").fetchone()
    assert row == ("UTC", "dark", Decimal("50000"))


def test_theme_must_be_dark_or_light(conn):
    with pytest.raises(errors.CheckViolation), conn.transaction():
        conn.execute("INSERT INTO app.user_profile (name, theme) VALUES ('x', 'pink')")


def test_initial_capital_must_be_positive(conn):
    with pytest.raises(errors.CheckViolation), conn.transaction():
        conn.execute("INSERT INTO app.user_profile (name, default_initial_capital) VALUES ('x', 0)")


def add_watchlist(conn, profile_id, name):
    return conn.execute("INSERT INTO app.watchlist (user_profile_id, name) VALUES (%s, %s) RETURNING id",
                        (profile_id, name)).fetchone()[0]


def test_watchlist_names_unique_per_profile(conn):
    kuba, ola = make_profile(conn, "kuba"), make_profile(conn, "ola")
    add_watchlist(conn, kuba, "Futures")
    add_watchlist(conn, ola, "Futures")
    with pytest.raises(errors.UniqueViolation), conn.transaction():
        add_watchlist(conn, kuba, "Futures")


def test_deleting_profile_removes_watchlists_and_items(conn):
    pid = make_profile(conn, "temp")
    wid = add_watchlist(conn, pid, "Futures")
    conn.execute("INSERT INTO app.watchlist_item (watchlist_id, instrument_id) VALUES (%s, %s)",
                 (wid, instrument_id(conn, "NQ")))
    conn.execute("DELETE FROM app.user_profile WHERE id = %s", (pid,))
    assert conn.execute("SELECT count(*) FROM app.watchlist_item WHERE watchlist_id = %s", (wid,)).fetchone()[0] == 0


def test_deleting_default_timeframe_clears_profile_setting(conn):
    tf = conn.execute("INSERT INTO market.timeframe (code, duration) VALUES ('2m', '2 minutes') RETURNING id").fetchone()[0]
    pid = make_profile(conn, "temp")
    conn.execute("UPDATE app.user_profile SET default_timeframe_id = %s WHERE id = %s", (tf, pid))
    conn.execute("DELETE FROM market.timeframe WHERE id = %s", (tf,))
    assert conn.execute("SELECT default_timeframe_id FROM app.user_profile WHERE id = %s", (pid,)).fetchone()[0] is None
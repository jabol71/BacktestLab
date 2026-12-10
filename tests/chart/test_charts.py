from decimal import Decimal

import pytest
from psycopg import errors

from tests.factories import add_indicator, make_layout, set_param


def test_indicator_catalog_is_seeded(conn):
    rows = conn.execute("""SELECT i.code, count(p.id) FROM chart.indicator i
                           LEFT JOIN chart.indicator_parameter p ON p.indicator_id = i.id GROUP BY i.code""").fetchall()
    assert dict(rows) == {"SMA": 1, "EMA": 1, "RSI": 1, "MACD": 3, "BBANDS": 2, "ATR": 1, "VWAP": 0}


def test_bbands_std_dev_definition(conn):
    row = conn.execute("""SELECT p.data_type, p.default_value, p.min_value, p.max_value
                          FROM chart.indicator_parameter p JOIN chart.indicator i ON i.id = p.indicator_id
                          WHERE i.code = 'BBANDS' AND p.name = 'std_dev'""").fetchone()
    assert row == ("float", "2.0", Decimal("0.1"), Decimal("5"))


def test_same_indicator_can_be_added_twice(conn):
    layout = make_layout(conn)
    add_indicator(conn, layout, "SMA")
    add_indicator(conn, layout, "SMA")
    assert conn.execute("SELECT count(*) FROM chart.chart_indicator WHERE chart_layout_id = %s", (layout,)).fetchone()[0] == 2


def test_parameter_of_other_indicator_is_rejected(conn):
    rsi = add_indicator(conn, make_layout(conn), "RSI")
    with pytest.raises(errors.ForeignKeyViolation), conn.transaction():
        conn.execute("""INSERT INTO chart.chart_indicator_param (chart_indicator_id, indicator_parameter_id, indicator_id, value)
                        SELECT %s, p.id, p.indicator_id, '2' FROM chart.indicator_parameter p
                        JOIN chart.indicator i ON i.id = p.indicator_id
                        WHERE i.code = 'BBANDS' AND p.name = 'std_dev'""", (rsi,))


def test_color_must_be_hex(conn):
    with pytest.raises(errors.CheckViolation), conn.transaction():
        add_indicator(conn, make_layout(conn), "SMA", color="red")


def test_line_width_between_1_and_5(conn):
    sma = add_indicator(conn, make_layout(conn), "SMA")
    with pytest.raises(errors.CheckViolation), conn.transaction():
        conn.execute("UPDATE chart.chart_indicator SET line_width = 6 WHERE id = %s", (sma,))


def test_layout_names_unique_per_profile(conn):
    make_layout(conn, "Mój NQ")
    with pytest.raises(errors.UniqueViolation), conn.transaction():
        make_layout(conn, "Mój NQ")


def test_deleting_layout_removes_indicators_and_params(conn):
    layout = make_layout(conn)
    rsi = add_indicator(conn, layout, "RSI")
    set_param(conn, rsi, "period", "21")
    conn.execute("DELETE FROM chart.chart_layout WHERE id = %s", (layout,))
    assert conn.execute("SELECT count(*) FROM chart.chart_indicator_param WHERE chart_indicator_id = %s", (rsi,)).fetchone()[0] == 0
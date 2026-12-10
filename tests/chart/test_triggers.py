import pytest
from psycopg import errors

from tests.factories import add_indicator, make_layout, set_param

VALIDATE = "SELECT app.validate_param(%s, %s, %s::numeric, %s::numeric)"


def test_updated_at_is_refreshed_on_update(conn):
    lid = conn.execute("""
        INSERT INTO chart.chart_layout (user_profile_id, name, instrument_id, timeframe_id, updated_at)
        SELECT p.id, 'Old', i.id, t.id, '2020-01-01 00:00+00'
        FROM app.user_profile p, market.instrument i, market.timeframe t
        WHERE p.name = 'default' AND i.symbol = 'NQ' AND t.code = '5m' RETURNING id""").fetchone()[0]
    conn.execute("UPDATE chart.chart_layout SET name = 'Renamed' WHERE id = %s", (lid,))
    updated, now = conn.execute("SELECT updated_at, now() FROM chart.chart_layout WHERE id = %s", (lid,)).fetchone()
    assert updated == now


@pytest.mark.parametrize("value,data_type,lo,hi", [
    ("14", "int", 2, 100), ("2.5", "float", 0.1, 5), ("1e2", "float", None, None),
    ("true", "bool", None, None), ("close", "text", None, None), ("-5", "int", None, None),
])
def test_valid_values_pass(conn, value, data_type, lo, hi):
    conn.execute(VALIDATE, (value, data_type, lo, hi))


@pytest.mark.parametrize("value,data_type,lo,hi", [
    ("abc", "int", None, None), ("10.5", "int", None, None), ("101", "int", 2, 100),
    ("0.05", "float", 0.1, 5), ("maybe", "bool", None, None), ("99999999999", "int", None, None),
])
def test_invalid_values_raise_check_violation(conn, value, data_type, lo, hi):
    with pytest.raises(errors.CheckViolation), conn.transaction():
        conn.execute(VALIDATE, (value, data_type, lo, hi))


def test_trigger_rejects_out_of_range_indicator_param(conn):
    rsi = add_indicator(conn, make_layout(conn), "RSI")
    with pytest.raises(errors.CheckViolation), conn.transaction():
        set_param(conn, rsi, "period", "500")


def test_trigger_accepts_valid_indicator_param(conn):
    rsi = add_indicator(conn, make_layout(conn), "RSI")
    set_param(conn, rsi, "period", "21")
    assert conn.execute("SELECT value FROM chart.chart_indicator_param WHERE chart_indicator_id = %s", (rsi,)).fetchone()[0] == "21"


def test_seeded_defaults_are_valid(conn):
    conn.execute("SELECT app.validate_param(default_value, data_type, min_value, max_value) FROM chart.indicator_parameter")
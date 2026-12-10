"""param validation

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-10 11:58:41.077498

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0009'
down_revision: Union[str, Sequence[str], None] = '0008'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION app.set_updated_at() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            NEW.updated_at := now();
            RETURN NEW;
        END;
        $$
    """)

    op.execute("""
        CREATE TRIGGER trg_set_updated_at
        BEFORE UPDATE ON chart.chart_layout
        FOR EACH ROW EXECUTE FUNCTION app.set_updated_at()
    """)

    op.execute("""
        CREATE FUNCTION app.validate_param(p_value text, p_data_type text, p_min numeric, p_max numeric)
        RETURNS void
        LANGUAGE plpgsql AS $$
        DECLARE
            v_num numeric;
        BEGIN
            IF p_data_type = 'int' THEN
                v_num := p_value::integer;
            ELSIF p_data_type = 'float' THEN
                v_num := p_value::float;
            ELSIF p_data_type = 'bool' THEN
                PERFORM p_value::boolean;
            END IF;

            IF v_num < p_min OR v_num > p_max THEN
                RAISE EXCEPTION '% value out of range [%, %]', p_value, p_min, p_max
                    USING ERRCODE = 'check_violation';
            END IF;

        EXCEPTION
            WHEN invalid_text_representation OR numeric_value_out_of_range THEN
                RAISE EXCEPTION 'Value % is not a valid % (range [%, %])', p_value, p_data_type, p_min, p_max
                    USING ERRCODE = 'check_violation';
        END;
        $$
    """)

    op.execute("""
        CREATE FUNCTION chart.validate_indicator_param() RETURNS trigger
        LANGUAGE plpgsql AS $$
        DECLARE
            p chart.indicator_parameter%ROWTYPE;
        BEGIN
            SELECT * INTO p FROM chart.indicator_parameter WHERE id = NEW.indicator_parameter_id;
            PERFORM app.validate_param(NEW.value, p.data_type, p.min_value, p.max_value);
            RETURN NEW;
        END;
        $$
    """)

    op.execute("""
        CREATE TRIGGER trg_validate_indicator_param
        BEFORE INSERT OR UPDATE ON chart.chart_indicator_param
        FOR EACH ROW EXECUTE FUNCTION chart.validate_indicator_param()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER trg_validate_indicator_param ON chart.chart_indicator_param")
    op.execute("DROP TRIGGER trg_set_updated_at ON chart.chart_layout")
    op.execute("DROP FUNCTION chart.validate_indicator_param()")
    op.execute("DROP FUNCTION app.validate_param(text, text, numeric, numeric)")
    op.execute("DROP FUNCTION app.set_updated_at()")

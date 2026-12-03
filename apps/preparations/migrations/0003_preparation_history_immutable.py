from django.db import migrations


IMMUTABILITY_SQL = """
CREATE FUNCTION preparation_history_immutable_fn() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'preparation history is immutable'
        USING ERRCODE = 'integrity_constraint_violation';
END;
$$;
CREATE TRIGGER preparation_immutable
BEFORE UPDATE OR DELETE ON preparations_preparation
FOR EACH ROW EXECUTE FUNCTION preparation_history_immutable_fn();
CREATE TRIGGER preparation_no_truncate
BEFORE TRUNCATE ON preparations_preparation
FOR EACH STATEMENT EXECUTE FUNCTION preparation_history_immutable_fn();
CREATE TRIGGER preparation_consumption_immutable
BEFORE UPDATE OR DELETE ON preparations_preparationconsumption
FOR EACH ROW EXECUTE FUNCTION preparation_history_immutable_fn();
CREATE TRIGGER preparation_consumption_no_truncate
BEFORE TRUNCATE ON preparations_preparationconsumption
FOR EACH STATEMENT EXECUTE FUNCTION preparation_history_immutable_fn();
"""

DROP_IMMUTABILITY_SQL = """
DROP TRIGGER IF EXISTS preparation_consumption_no_truncate ON preparations_preparationconsumption;
DROP TRIGGER IF EXISTS preparation_consumption_immutable ON preparations_preparationconsumption;
DROP TRIGGER IF EXISTS preparation_no_truncate ON preparations_preparation;
DROP TRIGGER IF EXISTS preparation_immutable ON preparations_preparation;
DROP FUNCTION IF EXISTS preparation_history_immutable_fn();
"""


class Migration(migrations.Migration):
    dependencies = [
        ("preparations", "0002_alter_preparationconsumption_movement"),
        ("recipes", "0002_remove_recipeingredient_uniq_material_recipe_and_more"),
    ]

    operations = [migrations.RunSQL(IMMUTABILITY_SQL, reverse_sql=DROP_IMMUTABILITY_SQL)]

from django.db import migrations


SQL = """
CREATE FUNCTION replenishment_guard_request() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        IF NEW.version = 1 AND NEW.status = 'pending' THEN RETURN NEW; END IF;
    ELSIF TG_OP = 'UPDATE' THEN
        IF OLD.status = 'pending' AND NEW.version = OLD.version + 1
           AND (to_jsonb(OLD) - ARRAY['version','suggested_quantity','status','reviewed_by_id','reviewed_at'])
             = (to_jsonb(NEW) - ARRAY['version','suggested_quantity','status','reviewed_by_id','reviewed_at'])
           AND ((NEW.status = 'pending' AND OLD.suggested_quantity <> NEW.suggested_quantity)
             OR (NEW.status IN ('approved','rejected') AND OLD.suggested_quantity = NEW.suggested_quantity))
        THEN RETURN NEW; END IF;
    END IF;
    RAISE EXCEPTION 'Escritura de solicitud no permitida' USING ERRCODE = '23514';
END;
$$;
CREATE TRIGGER guard_request BEFORE INSERT OR UPDATE OR DELETE ON replenishment_replenishmentrequest
FOR EACH ROW EXECUTE FUNCTION replenishment_guard_request();

CREATE FUNCTION replenishment_guard_event() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'INSERT' AND EXISTS (
        SELECT 1 FROM replenishment_replenishmentrequest r
        WHERE r.id = NEW.request_id AND r.version = NEW.version
    ) THEN RETURN NEW; END IF;
    RAISE EXCEPTION 'Evento histórico inmutable o versión incorrecta' USING ERRCODE = '23514';
END;
$$;
CREATE TRIGGER guard_event BEFORE INSERT OR UPDATE OR DELETE ON replenishment_requestevent
FOR EACH ROW EXECUTE FUNCTION replenishment_guard_event();

CREATE TRIGGER request_no_truncate BEFORE TRUNCATE ON replenishment_replenishmentrequest
FOR EACH STATEMENT EXECUTE FUNCTION preparation_history_immutable_fn();
CREATE TRIGGER event_no_truncate BEFORE TRUNCATE ON replenishment_requestevent
FOR EACH STATEMENT EXECUTE FUNCTION preparation_history_immutable_fn();

CREATE FUNCTION replenishment_check_event() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    expected_kind text;
BEGIN
    IF TG_OP = 'INSERT' THEN expected_kind := 'created';
    ELSIF NEW.status = 'pending' THEN expected_kind := 'quantity';
    ELSE expected_kind := 'review';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM replenishment_requestevent e
        WHERE e.request_id = NEW.id AND e.version = NEW.version AND e.kind = expected_kind
          AND e.new_quantity = NEW.suggested_quantity AND e.new_status = NEW.status
          AND e.previous_quantity IS NOT DISTINCT FROM OLD.suggested_quantity
          AND e.previous_status = COALESCE(OLD.status, '')
          AND (expected_kind <> 'created' OR (e.authorship = NEW.authorship AND e.actor_id IS NOT DISTINCT FROM NEW.created_by_id AND e.occurred_at = NEW.created_at))
          AND (expected_kind <> 'review' OR (e.actor_id = NEW.reviewed_by_id AND e.occurred_at = NEW.reviewed_at))
          AND ((expected_kind = 'review' AND e.consumption_id IS NULL) OR EXISTS (
              SELECT 1 FROM preparations_preparationconsumption c
              JOIN preparations_preparation p ON p.id = c.preparation_id
              JOIN inventory_inventorymovement m ON m.id = c.movement_id
              WHERE c.id = e.consumption_id AND c.material_id = NEW.material_id
                AND p.organization_id = NEW.organization_id AND m.organization_id = NEW.organization_id
                AND m.raw_material_id = NEW.material_id AND m.unit_id = NEW.base_unit_id
                AND c.base_unit_id = NEW.base_unit_id AND m.movement_type = 'consumption'
                AND expected_kind <> 'review'
          ))
    ) THEN RAISE EXCEPTION 'Falta el evento histórico correspondiente' USING ERRCODE = '23514';
    END IF;
    RETURN NULL;
END;
$$;
CREATE CONSTRAINT TRIGGER request_has_event AFTER INSERT OR UPDATE ON replenishment_replenishmentrequest
DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION replenishment_check_event();
"""

REVERSE_SQL = """
DROP TRIGGER request_no_truncate ON replenishment_replenishmentrequest;
DROP TRIGGER event_no_truncate ON replenishment_requestevent;
DROP TRIGGER request_has_event ON replenishment_replenishmentrequest;
DROP TRIGGER guard_event ON replenishment_requestevent;
DROP TRIGGER guard_request ON replenishment_replenishmentrequest;
DROP FUNCTION replenishment_check_event(), replenishment_guard_event(), replenishment_guard_request();
"""


class Migration(migrations.Migration):
    dependencies = [("replenishment", "0001_initial")]
    operations = [migrations.RunSQL(SQL, REVERSE_SQL)]

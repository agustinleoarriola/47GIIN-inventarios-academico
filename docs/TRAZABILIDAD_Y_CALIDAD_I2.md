# Trazabilidad y validación de la Iteración 2

**Actualizado:** 02/12/2026. **Estado:** T11 aceptada e integrada; T12 en rama para revisión técnica. La planificación y estimaciones originales se conservan. Los resultados de la propuesta operativa no implican aprobación docente.

| Tarea / HU | PB | Issue | Código o artefacto | Verificación registrada | Estado |
|---|---|---|---|---|---|
| T11 / HU-I2-01 — mantenimiento de materias primas | PB-022 | [#12](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/12) | `apps/catalog` | Tutor: 43/43 en PostgreSQL 16.2 sobre `028aefa`; post-merge: 43/43 en PostgreSQL 16.2, 22 migraciones, `check` sin incidencias y sin cambios de migración. | Done; PR #18 integrada en `main`. |
| T12 / HU-I2-02 — modelo de recetas e ingredientes | PB-008 | [#15](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/15) | `apps/recipes/models.py`, migración `0001_initial.py`, `apps/recipes/tests.py` | Tutor revisó `6ef90e6`: 52/52 y 23 migraciones en PostgreSQL 16.2. Corrección ampliada: 60/60 pruebas locales en PostgreSQL 16.2; [Actions run 46924882039](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46924882039) en PG17.12 con 60/60, migraciones y checks limpios. | Implementación propuesta; revisión independiente final pendiente; issue abierta. |

## Cobertura técnica de T12

| Verificación T12 | Criterio | Prueba automatizada |
|---|---|---|
| T12-01 | Código de receta único por organización; mismo código permitido en otra organización. | `test_recipe_code_is_unique_per_organization_but_scoped_by_org`; `test_database_enforces_recipe_code_uniqueness` |
| T12-02 | Cantidad guardada y recuperada exactamente como Decimal/NUMERIC(24,6). | `test_ingredient_persists_exact_decimal_and_numeric_column` |
| T12-03 | Cantidad positiva y escala representable; entradas inválidas no persisten. | `test_ingredient_must_be_positive_and_exactly_representable`; `test_database_constraints_reject_nonpositive_amount_and_duplicate` |
| T12-04 | Unidad de ingrediente compatible con la dimensión base del material. | `test_incompatible_unit_is_rejected` |
| T12-05 | Materia prima de la misma organización que la receta. | `test_ingredient_must_match_recipe_organization` |
| T12-06 | Una sola relación por materia prima y receta. | `test_duplicate_material_within_recipe_is_rejected`; `test_database_constraints_reject_nonpositive_amount_and_duplicate` |
| T12-07 | Baja lógica conserva ingrediente existente y bloquea una asociación nueva con material inactivo. | `test_inactive_material_cannot_be_added_but_existing_reference_is_preserved` |
| T12-08 | Impide reasignar un ingrediente existente a una materia prima inactiva y conserva el vínculo anterior. | `test_inactive_material_cannot_be_assigned_to_existing_ingredient` |
| T12-09 | Receta y materia prima no cambian de organización tras crearse. | `test_recipe_organization_is_immutable_after_creation`; `test_raw_material_organization_is_immutable_after_creation` |
| T12-10 | La validación no confía en instancias relacionadas obsoletas; usa organización, estado y dimensión persistidos. | `test_stale_material_instance_cannot_create_ingredient_after_deactivation`; `test_stale_cached_organization_cannot_bypass_tenant_validation`; `test_stale_recipe_instance_cannot_bypass_persisted_organization_validation`; `test_stale_unit_instance_cannot_bypass_persisted_dimension_validation` |
| T12-11 | No permite trasladar a otra receta una asociación histórica con material inactivo; permite editar esa relación sin cambiarla. | `test_inactive_historical_association_cannot_be_moved_to_another_recipe`; `test_inactive_material_cannot_be_added_but_existing_reference_is_preserved` |

Estas pruebas verifican el submodelo y no satisfacen por sí solas PT-I2-03, que incluye el CRUD completo de recetas e ingredientes planificado para T13. La autorización y el aislamiento de solicitudes del CRUD también esperan T13; en T12 se prueba la regla de pertenencia al impedir el vínculo entre organizaciones.

## Estado de seguimiento

- PR #18 está integrada; issue #12 cerrada y HU-I2-01/T11 en Done.
- HU-I2-02 y T12 están en In Progress; issue #15 permanece abierta.
- Rama T12: `feat/t12-recipe-model`, basada en el merge commit de T11; no integrada en `main`.
- Las correcciones y 60 pruebas pasan localmente en PostgreSQL 16.2 y en GitHub Actions/PostgreSQL 17.12 (run `46924882039`). El tutor debe revisar los arreglos antes de la aceptación de T12.
- No se anotan horas efectivas. T12 conserva la estimación académica de 2 h.

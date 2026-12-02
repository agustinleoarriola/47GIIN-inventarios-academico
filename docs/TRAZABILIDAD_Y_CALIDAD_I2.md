# Trazabilidad y validación de la Iteración 2

**Actualizado:** 02/12/2026. **Estado:** T11 integrada; T12 integrada y validada técnicamente, pendiente de aceptación funcional expresa; T13 en desarrollo. La planificación y estimaciones originales se conservan. Los resultados de la propuesta operativa no implican aprobación docente.

| Tarea / HU | PB | Issue | Código o artefacto | Verificación registrada | Estado |
|---|---|---|---|---|---|
| T11 / HU-I2-01 — mantenimiento de materias primas | PB-022 | [#12](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/12) | `apps/catalog` | Tutor: 43/43 en PostgreSQL 16.2 sobre `028aefa`; post-merge: 43/43 en PostgreSQL 16.2, 22 migraciones, `check` sin incidencias y sin cambios de migración. | Done; PR #18 integrada en `main`. |
| T12 / HU-I2-02 — modelo de recetas e ingredientes | PB-008 | [#15](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/15) | `apps/recipes/models.py`, migración `0001_initial.py`, `apps/recipes/tests.py` | Tutor: 60/60 y 23 migraciones en PostgreSQL 16.2 sobre `a019cfc`; [Actions run 46924882039](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46924882039) validó `643ce62`; tras integrar PR #19, [run 46968792813](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46968792813) satisfactorio sobre `b063330`. | Integrada en `main`; validación técnica completada; issue #15 abierta mientras falta aceptación funcional expresa. |

| T13 / HU-I2-02 — CRUD de recetas e ingredientes | PB-027, PB-028 | [#13](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/13) | `apps/recipes/forms.py`, `views.py`, `urls.py`, plantillas y pruebas | Revisión independiente reprodujo el defecto de duplicados sobre `4411840`. Corrección local: 72/72 en PostgreSQL 16.2; Actions [46972475293](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46972475293) pasó 72/72 en PostgreSQL 17.12. 23 migraciones; checks y migraciones pendientes limpios. | En desarrollo; rama `feat/t13-recipe-crud`; PR #20 e issue abiertas. |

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

T12 verifica el submodelo; T13 añade los flujos de interfaz, autorización y aislamiento. Ninguna de las dos implementa operaciones de inventario. Los casos de T13 se detallan en [RESULTADOS_T13.md](RESULTADOS_T13.md).

## Estado de seguimiento

- PR #18 está integrada; issue #12 cerrada y HU-I2-01/T11 en Done.
- HU-I2-02 permanece en In Progress; T12 está integrada y técnicamente validada, pero issue #15 continúa abierta hasta aceptación funcional expresa.
- T12 se integró mediante PR #19 en el merge commit `b0633305dd2e286f87dd462c717003f21e1db9e3`; el Actions run `46968792813` terminó satisfactoriamente.
- T13 comenzó en `feat/t13-recipe-crud`; issue #13 permanece abierta e In Progress. No se iniciaron T14–T16.
- No se anotan horas efectivas. T12 conserva la estimación académica de 2 h.

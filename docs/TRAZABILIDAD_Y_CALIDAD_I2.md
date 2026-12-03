# Trazabilidad y validación de la Iteración 2

**Actualizado:** 03/12/2026. **Estado:** T11–T14 integradas y aceptadas dentro de sus alcances; T15 comienza en una rama independiente. HU-I2-03 permanece In Progress. La planificación y estimaciones originales se conservan. Los resultados de la propuesta operativa no implican aprobación docente.

| Tarea / HU | PB | Issue | Código o artefacto | Verificación registrada | Estado |
|---|---|---|---|---|---|
| T11 / HU-I2-01 — mantenimiento de materias primas | PB-022 | [#12](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/12) | `apps/catalog` | Tutor: 43/43 en PostgreSQL 16.2 sobre `028aefa`; post-merge: 43/43 en PostgreSQL 16.2, 22 migraciones, `check` sin incidencias y sin cambios de migración. | Done; PR #18 integrada en `main`. |
| T12 / HU-I2-02 — modelo de recetas e ingredientes | PB-008 | [#15](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/15) | `apps/recipes/models.py`, migración `0001_initial.py`, `apps/recipes/tests.py` | Tutor: 60/60 y 23 migraciones en PostgreSQL 16.2 sobre `a019cfc`; [Actions run 46924882039](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46924882039) validó `643ce62`; tras integrar PR #19, [run 46968792813](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46968792813) satisfactorio sobre `b063330`. | Done; PR #19 integrada; issue #15 cerrada tras aceptación funcional. |
| T14 / HU-I2-03 — movimientos y stock inicial | PB-010, PB-026 | [#14](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/14) | `apps/inventory`, migraciones y comando `seed_i2_initial_stock` | Tutor: revisión independiente de `e567c66`, 88/88 PostgreSQL 16.2, 24 migraciones, checks limpios y Actions PG 17.12; reprodujo la regresión dimensional y confirmó su corrección. Tras merge PR #21, verificación propia: 88/88 PostgreSQL 16.2; Actions [47004682621](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47004682621), 88/88 PG 17.12. | Done; PR #21 integrada en `0e7690f`; issue #14 cerrada tras aceptación. HU-I2-03 sigue In Progress. |
| T15 / HU-I2-03 — preparaciones y consumos transaccionales | PB-029, PB-030 | [#16](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/16) | `apps/preparations`, servicio de consumo limitado, snapshots y nueva protección histórica | Revisión independiente sobre `9a73b87`: tutor confirmó 104/104, 30 migraciones, checks limpios y Actions satisfactorio; detectó que un ingrediente añadido después podía consumirse en una preparación histórica. Corrección local: 106/106 en PostgreSQL 16.2 limpio, 30 migraciones, `check` y `makemigrations --check` correctos. Actions de esta corrección pendiente. | In Progress; PR #22 abierta en `feat/t15-preparations-consumption`; issue abierta; revisión técnica de las correcciones pendiente. T16 no iniciada. |

| T13 / HU-I2-02 — CRUD de recetas e ingredientes | PB-027, PB-028 | [#13](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/13) | `apps/recipes/forms.py`, `views.py`, `urls.py`, plantillas y pruebas | Revisión independiente del tutor sobre `4005ec7`: 72/72 en PostgreSQL 16.2 y defectos de duplicados corregidos; tras el merge `34b89a4`, repetición local 72/72 en PostgreSQL 16.2 y Actions [46974386917](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46974386917) 72/72 en PostgreSQL 17.12. 23 migraciones y checks limpios. | Done; PR #20 integrada; issue #13 cerrada tras aceptación funcional. |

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

T12 verifica el submodelo; T13 añade los flujos de interfaz, autorización y aislamiento. T12 y T13 no implementaron operaciones de inventario; estas comienzan en T14, cuyos casos y límites se detallan en [RESULTADOS_T14.md](RESULTADOS_T14.md). Los casos de T13 se detallan en [RESULTADOS_T13.md](RESULTADOS_T13.md).

## Estado de seguimiento

- PR #18 está integrada; issue #12 cerrada y HU-I2-01/T11 en Done.
- T12 y T13 fueron aceptadas funcionalmente por el estudiante, sus issues #15 y #13 quedaron cerradas y el proyecto muestra T12/T13/HU-I2-02 como Done.
- T12 se integró mediante PR #19 en `b0633305dd2e286f87dd462c717003f21e1db9e3`; T13 mediante PR #20 en `34b89a45adafc103567a05ad970ca13c845b9080`. La suite posintegración fue 72/72 en PostgreSQL 16.2 y Actions run `46974386917` fue satisfactorio en PostgreSQL 17.12.
- T14 se aceptó y se integró mediante PR #21 en merge commit `0e7690f`; issue #14 cerrada. La revisión independiente del tutor sobre `e567c66` y la verificación posintegración de esta sesión se registran por separado en `RESULTADOS_T14.md`. Ambas reportan 88/88 pruebas; Actions posmerge run `47004682621` pasó sobre PostgreSQL 17.12.
- T15 comenzó el 03/12/2026 en `feat/t15-preparations-consumption`, desde el main actualizado. Tras la revisión independiente de `9a73b87`, se añadió una barrera de registro que impide consumos posteriores a la preparación. La suite local pasó 106/106 en PostgreSQL 16.2, 30 migraciones, `check` y migraciones pendientes correctas; Actions de esta nueva corrección está pendiente. Issue #16 y PR #22 siguen abiertas; estimación original sin cambios; HU-I2-03 continúa In Progress. T16 y T17 no se han iniciado.
- No se anotan horas efectivas. T12 conserva la estimación académica de 2 h.

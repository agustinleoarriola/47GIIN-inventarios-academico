# Resultados de T12 — modelo de recetas e ingredientes (PB-008)

**Fecha de ejecución:** 02/12/2026.
**Issue:** [#15 — T12, modelar recetas e ingredientes](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/15).
**Historia:** HU-I2-02. **Rama:** `feat/t12-recipe-model`, creada desde `main` después de integrar T11.
**Estado:** integrada en `main` mediante PR #19; aceptación funcional registrada el 02/12/2026; issue #15 cerrada y T12 en Done. HU-I2-02 quedó en Done tras la aceptación de T13.
**Estimación de planificación:** 2 h; es una previsión aprobada, no un registro de horas reales.
**Datos:** solo registros ficticios.

## Alcance implementado

Se incorporó `apps.recipes` con los modelos `Recipe` y `RecipeIngredient`, su migración inicial y pruebas. No se implementaron vistas, formularios, administración de recetas ni CRUD de T13. Tampoco se añadieron movimientos, saldos, preparaciones, consumos o transacciones de T14–T16.

- `Recipe` pertenece a una `Organization`; su código es único por organización mediante validación del modelo y `UNIQUE (organization_id, code)` en PostgreSQL.
- `RecipeIngredient` referencia una receta, una `RawMaterial`, una cantidad `Decimal` y una unidad. La combinación `(recipe, raw_material)` es única.
- La cantidad usa `ExactDecimalField(24, 6)` y PostgreSQL `NUMERIC(24,6)`. Es positiva, finita y debe poder convertirse exactamente a la unidad base del material mediante `convert_quantity`.
- El modelo rechaza materiales de otra organización, unidades de magnitud incompatible y nuevas asociaciones a materias primas inactivas.
- La clave foránea a materia prima es `PROTECT`: la baja lógica conserva las referencias existentes y el borrado físico queda bloqueado mientras haya ingredientes asociados.

Las reglas de dimensión, organización y estado activo consultan otras filas y se validan en el modelo/ORM. No son restricciones relacionales que protejan escrituras SQL directas; `bulk_create` también omite la validación de modelo. Las restricciones de unicidad y cantidad positiva sí quedan en PostgreSQL. Este límite se documenta para que T13 use los servicios/validación del modelo y pruebe sus rutas de escritura.

## Correcciones tras la revisión independiente de `6ef90e6`

La revisión del tutor sobre una base nueva PostgreSQL 16.2 confirmó 52/52 pruebas, 23 migraciones, `check` limpio y sin cambios de migración. También reportó tres defectos reproducibles: reasignación de ingredientes a materiales inactivos, cambio de organización en recetas y validación dependiente de instancias relacionadas almacenadas en caché.

Se corrigieron en la rama antes de integrar la PR #19 en `main`:

- `RecipeIngredient.clean()` vuelve a consultar Recipe, RawMaterial y Unit en la base de datos. Para material inactivo solo permite guardar si esa misma relación ya existía; una alta o reasignación se rechaza. Esto preserva referencias históricas tras la baja lógica.
- `Recipe.save()` rechaza cambiar `organization_id` tras la creación.
- `RawMaterial.save()` también impide mover una materia prima existente a otra organización, evitando romper referencias y límites de tenant desde las rutas ORM ordinarias.
- Se incorporan regresiones para reasignación inactiva, conservación de relación histórica, cambios de organización y objetos RawMaterial, Recipe y Unit obsoletos. Las pruebas alteran filas por `QuerySet.update()` para acreditar que RecipeIngredient consulta PostgreSQL y detecta el estado persistido.

En la comprobación adicional solicitada, la nueva prueba primero falló con la lógica anterior: un ingrediente con materia prima inactiva podía trasladarse a otra receta. La validación ahora compara el par persistido `(recipe_id, raw_material_id)` con el par propuesto. Una edición de los demás campos mantiene permitida la misma pareja histórica; cambiar cualquiera de los dos identificadores se rechaza para materiales inactivos.

Los métodos `QuerySet.update()`, `bulk_create()` y SQL directo pueden omitir `save()`/`clean()` y, por ello, evadir la inmutabilidad organizativa. Las aplicaciones futuras deben escribir mediante los modelos/servicios validados; T12 no añade triggers SQL.

## Criterios de aceptación de T12

| Criterio | Resultado | Evidencia |
|---|---|---|
| Modelo de receta e ingrediente con claves/relaciones | Implementado | `apps/recipes/models.py`, migración `0001_initial` |
| Código de receta único dentro de organización | Validado en modelo y base de datos | `uniq_recipe_code_org`; pruebas de unicidad ORM y DB |
| Materia prima de la misma organización, usando valores persistidos | Validación de modelo antes de guardar; lectura fresca de relaciones | `test_ingredient_must_match_recipe_organization`, `test_stale_cached_organization_cannot_bypass_tenant_validation` |
| Cantidad positiva, Decimal/NUMERIC y unidad compatible | Validado con `ExactDecimalField` y `convert_quantity` | Check SQL, prueba de precisión/positividad/unidad, inspección `information_schema` |
| Sin ingrediente duplicado por receta | Validación de modelo y restricción SQL | `uniq_material_recipe`; prueba ORM y `bulk_create` |
| Integridad ante baja lógica de materia prima | Referencias existentes se conservan; material inactivo no se añade ni reasigna a una relación | FK `PROTECT`, `test_inactive_material_cannot_be_added_but_existing_reference_is_preserved`, `test_inactive_material_cannot_be_assigned_to_existing_ingredient` |
| Organización estable en Recipe y RawMaterial | Cambio rechazado en `save()` una vez persistido | `test_recipe_organization_is_immutable_after_creation`, `test_raw_material_organization_is_immutable_after_creation` |
| Migración y esquema verificables | Migración aplicada y comprobación de migraciones limpia | ejecución local descrita abajo |

La pertenencia organizativa y la dimensión son controles de la capa de aplicación, no controles completos ante SQL arbitrario. El CRUD, la autorización de las operaciones futuras y el catálogo de recetas siguen pendientes en T13.

## Verificación ejecutada

Entorno local temporal: Python 3.12.14, Django 5.2.19, Psycopg 3.3.9 y PostgreSQL 16.2 mediante pgserver 0.1.4. No se utilizó SQLite. PostgreSQL escuchó por TCP local; el entorno no permite sockets Unix. La primera ejecución descubrió una carencia en la validación de unicidad del modelo `Recipe`; se añadió `full_clean()` al guardar y una prueba de restricción SQL, y luego se repitió la suite completa.

| Comprobación | Resultado observado |
|---|---|
| `python manage.py makemigrations recipes` | Generó `apps/recipes/migrations/0001_initial.py` con Recipe, RecipeIngredient y restricciones de unicidad/positividad. |
| `python manage.py migrate --noinput` en base nueva | Aplicó las migraciones de Django y la nueva `recipes.0001_initial` correctamente. |
| `python manage.py check` | Sin incidencias. |
| `python manage.py makemigrations --check --dry-run` | Sin cambios de migración pendientes. |
| `python manage.py test --verbosity 1` | Ejecución original: 52/52; correcciones iniciales: 59/59; tras el caso de traslado: **60/60 superadas** en PostgreSQL 16.2 (8 acceso, 24 catálogo/T11, 11 unidades y 17 recetas/T12). |
| GitHub Actions con Docker Compose/PostgreSQL 17.12 | [Run 46908929173](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46908929173), commit `a92b765`: 52/52 pruebas; migración, `check`, `makemigrations --check` y respuesta HTTP 200 del login satisfactorios. |

La ejecución inicial de la suite antes del refuerzo de `Recipe.save()` tuvo un error en la prueba de código duplicado: PostgreSQL rechazaba el duplicado, pero el modelo no lo traducía antes a `ValidationError`. Se corrigió el guardado y se añadió una prueba separada de la restricción SQL. En la repetición local final y en GitHub Actions, las 52 pruebas pasaron.

## Verificación posterior a los defectos

| Comprobación | Resultado |
|---|---|
| Reproducción del traslado con lógica anterior | La prueba `test_inactive_historical_association_cannot_be_moved_to_another_recipe` falló como se esperaba porque no se elevó `ValidationError`; el defecto quedó reproducido. |
| Prueba dirigida tras la corrección | Superada en PostgreSQL 16.2; el traslado se rechaza y se conserva la pareja original. |
| Suite completa en PostgreSQL 16.2 | **60/60 superadas** tras nueva inicialización de la base, incluidas todas las pruebas de relaciones obsoletas y el traslado de asociación inactiva. |
| Migraciones en base nueva PostgreSQL 16.2 | **23 migraciones aplicadas**, incluida `recipes.0001_initial`. |
| `python manage.py check` | Sin incidencias. |
| `python manage.py makemigrations --check --dry-run` | Sin cambios de migración pendientes. |
| GitHub Actions en PostgreSQL 17.12 | [Run 46924882039](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46924882039), commit `643ce62`: **60/60 pruebas superadas**; migraciones, `check`, `makemigrations --check` y HTTP 200 satisfactorios. |

Entorno local: Python 3.12.16, Django 5.2.19, Psycopg 3.3.9 y PostgreSQL 16.2 (pgserver 0.1.4), conectado por TCP local. La suite y comprobaciones de la tabla se ejecutaron en esta sesión; no son la revisión independiente del tutor.

## Esquema y diseño

El diagrama ER actualizado y la justificación de claves, precisión y límites están en [MODELO_DATOS_I1.md](MODELO_DATOS_I1.md), sección «Extensión del submodelo — T12». El modelo completo del producto y su verificación formal hasta 3FN siguen pendientes; T12 solo amplía el submodelo inicial.

## Estado al cierre de la revisión inicial de T12 (histórico)

- Aceptación funcional del estudiante; la revisión técnica independiente ya concluyó.
- La CI original validó `a92b765`; el run final `46924882039` validó 60 pruebas y las correcciones en PostgreSQL 17.12. La rama incorpora después un commit de fusión documental para sincronizar la base de la PR; no modifica el código ni las pruebas validadas.
- El uso futuro por vistas/servicios de T13 debe conservar la validación de pertenencia, material activo, dimensión y precisión; `bulk_create` y SQL directo pueden omitir reglas de modelo.
- PB-008 integral y los criterios completos de HU-I2-02 permanecen abiertos; no se declara terminada la historia.

En ese momento la PR #19 estaba integrada y la aceptación funcional del estudiante seguía pendiente. El registro final de aceptación del 02/12 que aparece más abajo actualiza ese estado; no se registran horas reales.


## Integración y verificación del tutor (02/12/2026)

La revisión técnica definitiva del tutor principal validó el commit `a019cfc` en PostgreSQL 16.2 nuevo: 60/60 pruebas, 23 migraciones, `check` sin incidencias y sin cambios de migración pendientes. También confirmó la corrección del caso de asociación histórica a materia prima inactiva. GitHub Actions sobre `643ce62` fue satisfactorio.

La PR [#19](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/19) se integró en `main` con merge commit `b0633305dd2e286f87dd462c717003f21e1db9e3`. La suite local posterior al merge volvió a superar **60/60** sobre PostgreSQL 16.2. El [Actions run 46968792813](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46968792813) finalizó satisfactoriamente sobre PostgreSQL 17.12. Los cambios documentales posteriores al commit que revisó el tutor no alteraron la implementación.

## Aceptación y cierre (02/12/2026)

El estudiante confirmó la aceptación funcional de T12 tras la revisión técnica definitiva. La issue [#15](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/15) se cerró como completada y T12 se actualizó a Done en GitHub Projects. HU-I2-02 no se cerró en ese momento porque T13 seguía pendiente. No se anotan horas reales.

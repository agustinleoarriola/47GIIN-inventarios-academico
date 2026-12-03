# Resultados de T13 — CRUD de recetas y componentes (PB-027/PB-028)

**Fecha de ejecución:** 02/12/2026.  
**Issue:** [#13 — Implementar CRUD de recetas y componentes](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/13).  
**Historia:** HU-I2-02. **Rama:** `feat/t13-recipe-crud`, creada desde `main` después de integrar T12.  
**Estado:** PR #20 integrada en `main`; revisión técnica y aceptación funcional completadas el 02/12/2026; issue #13 cerrada y T13 en Done.  
**Previsión académica:** 3 h; no es un registro de horas trabajadas.  
**Datos:** pruebas y ejemplos exclusivamente ficticios.

## Alcance implementado

- Listado, detalle, alta, edición y baja lógica de recetas. El detalle de recetas inactivas mantiene accesibles sus componentes históricos; no aparecen en el listado activo.
- Alta, edición y eliminación mediante POST de ingredientes. Las bajas de receta son lógicas; sus ingredientes y referencias permanecen.
- Los formularios consultan materias primas de la organización autorizada y solo ofrecen materias primas activas para nuevas asociaciones. Una asociación histórica a materia prima inactiva se conserva al editar otros datos, conforme a la validación de T12.
- Cantidades positivas, finitas y exactamente representables se validan en formularios y en los modelos T12. Las unidades deben tener magnitud compatible y `convert_quantity` debe producir una equivalencia exacta. La persistencia existente continúa usando Decimal/NUMERIC.
- Las vistas aplican el control en servidor: Responsable de barra puede consultar y gestionar; Administración puede consultar; Bartender y usuario anónimo reciben denegación/redirección. Esta decisión acotada sigue la matriz actual y el actor de HU-I2-02; no amplía permisos de escritura a Administración.
- Las consultas de recetas y las operaciones de componentes se limitan a la organización de la membresía activa. Los identificadores de receta e ingrediente de otra organización no son accesibles por URL directa. Las materias primas foráneas se excluyen del formulario y se rechazan en POST manipulado. La lectura también filtra asociaciones inconsistentes que pudieran haber entrado por una escritura que omita el ORM validado.
- Consultar o editar recetas no actualiza materias primas, cantidades de inventario ni movimientos. T14–T16 todavía no están implementadas.

T13 reutilizó inicialmente el esquema de T12, sin migración nueva. En la corrección de T15, la operación de retirar un ingrediente se convirtió en baja lógica (`RecipeIngredient.is_active`) para conservar asociaciones utilizadas en snapshots; el componente deja de ofrecer acciones de edición y se excluye de preparaciones nuevas. Esta decisión mantiene la retirada solicitada y protege el historial. No existe un modelo de versiones de la receta completa.

## Verificaciones ejecutadas en esta sesión

Entorno local temporal, no SQLite: Python 3.12.16, Django 5.2.19, Psycopg 3.3.9 y PostgreSQL 16.2 (pgserver 0.1.4) sobre una base recién inicializada. Se aplicaron 23 migraciones.

| Comprobación | Resultado |
|---|---|
| `python manage.py migrate --noinput` en base nueva | 23 migraciones aplicadas correctamente, incluida la migración existente `recipes.0001_initial`; T13 no añade migraciones. |
| `python manage.py check` | Sin incidencias. |
| `python manage.py makemigrations --check --dry-run` | Sin cambios de migración pendientes. |
| `python manage.py test --verbosity 1` | **72/72 pruebas superadas** sobre PostgreSQL 16.2: 8 acceso, 24 catálogo/T11, 11 unidades y precisión, 17 modelo de recetas/T12 y 12 pruebas de CRUD T13. |
| GitHub Actions / Docker Compose/PostgreSQL 17.12 | [Run 46972475293](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46972475293), commit `467be4b`: **72/72 pruebas superadas**, 23 migraciones, `check` y `makemigrations --check` limpios, endpoint HTTP 200. |

### Casos T13 cubiertos por pruebas

| Criterio | Prueba automatizada |
|---|---|
| Alta, listado, detalle, edición y baja lógica de recetas | `test_responsable_can_create_read_edit_and_soft_delete_recipe` |
| Añadir, modificar y retirar un ingrediente; equivalencia exacta 0,7 L = 700 ml | `test_responsable_can_add_edit_and_remove_ingredient_exactly` |
| GET de formulario utilizable, valores positivos, escala exacta y magnitud compatible | `test_invalid_component_amount_precision_and_dimension_do_not_persist` |
| Edición inválida sin cambios parciales | `test_invalid_ingredient_edit_preserves_the_persisted_component` |
| Alta duplicada muestra error y conserva el componente original | `test_adding_duplicate_component_returns_validation_error_without_changes` |
| Reasignación a una materia ya presente muestra error y conserva ambos componentes | `test_editing_component_to_duplicate_material_returns_error_and_preserves_rows` |
| Edición únicamente de cantidad continúa funcionando | `test_editing_only_ingredient_quantity_remains_valid` |
| Código duplicado sin sobrescribir la receta existente | `test_duplicate_recipe_code_is_rejected_without_changing_existing_recipe` |
| Aislamiento por organización en URL/POST y protección ante una relación foránea inconsistente | `test_foreign_recipe_ids_are_hidden_and_foreign_material_is_rejected` |
| Perfil Responsable/Admin/Bartender, usuario anónimo y autorización en servidor | `test_authorization_is_enforced_server_side_for_each_profile`; `test_inactive_membership_is_denied` |
| Baja lógica conserva componentes; consultas no mutan datos de inventario | `test_soft_delete_preserves_ingredients_and_consultation_does_not_mutate_stock` |

Los formularios comprueban duplicados antes del guardado y excluyen el ingrediente editado al buscar conflictos. Las operaciones se ejecutan dentro de una transacción; `ValidationError` e `IntegrityError` del guardado se convierten en errores de formulario visibles. Esto también cubre una colisión de unicidad que ocurra entre la validación y la escritura. Las pruebas verifican HTTP 200 y conservación de los registros originales ante altas y ediciones duplicadas.

## Corrección tras la revisión independiente

El tutor reprodujo en `4411840` que el índice único `(recipe_id, raw_material_id)` era la única defensa al añadir una materia prima repetida o al reasignar un ingrediente a otra que ya pertenecía a la receta. PostgreSQL rechazaba la escritura y preservaba los datos, pero la excepción no se mostraba en el formulario. La validación explícita de `RecipeIngredientForm` detecta el conflicto y excluye `self.instance.pk` durante una edición. El guardado atómico captura las validaciones del modelo y conflictos de integridad para mostrar el error correspondiente sin dejar cambios parciales.

## Revisión independiente, aceptación e integración (02/12/2026)

El tutor principal revisó independientemente el commit `4005ec7` y confirmó 72/72 pruebas sobre PostgreSQL 16.2, 23 migraciones, `manage.py check` sin incidencias y la corrección de los casos de alta/reasignación duplicada. Verificó que las operaciones inválidas muestran errores y conservan los registros originales, y que la edición de cantidades válidas funciona. Estos resultados corresponden a su ejecución independiente, no a la ejecución local descrita arriba.

El estudiante aceptó funcionalmente T12 y T13 dentro del alcance establecido para I2. La PR [#20](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/20) se integró en `main` con merge commit `34b89a45adafc103567a05ad970ca13c845b9080`. Después del merge se volvió a ejecutar la suite en una base PostgreSQL 16.2 nueva: 72/72 pruebas, 23 migraciones, `check` y `makemigrations --check --dry-run` satisfactorios. GitHub Actions [run 46974386917](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46974386917) confirmó 72/72 en PostgreSQL 17.12 y las comprobaciones de migración/configuración.

La issue [#13](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/13) se cerró como completada y T13 se actualizó a Done. HU-I2-02 se actualizó a Done, ya que el estudiante aceptó ambas tareas y la historia seleccionada para I2 queda cubierta por T12 y T13 dentro del alcance acordado. La aceptación no declara terminado el alcance integral de PB-027/PB-028 fuera de los criterios de I2. No se registran horas reales.

## Comandos reproducibles

Con `.env` local configurado para PostgreSQL y el virtualenv del repositorio:

```sh
python manage.py migrate --noinput
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --verbosity 1
python manage.py runserver
```

Acceso: `/recetas/`. El formulario de receta crea primero la ficha; desde su detalle se gestionan los ingredientes. Todas las rutas de mutación requieren POST con CSRF.

## Estado previo a la aceptación funcional (histórico)

En esta etapa, la implementación satisfacía localmente los criterios de T13 descritos en el alcance y en `docs/SPRINT_2.md`; aún quedaban pendientes la nueva revisión técnica y la aceptación funcional, por lo que la issue #13 seguía abierta. El resultado final posterior del 02/12 queda registrado más abajo.

El modelo de roles para el sistema completo sigue pendiente; T13 aplica una política limitada al incremento. Las reglas entre tablas se validan por formularios/modelos y pueden omitirse mediante SQL directo o escrituras ORM masivas. La inspección defensiva evita mostrar o modificar por estas vistas un componente vinculado a una materia prima de otra organización. T13 no implementaba inventario, saldo, preparación, consumo ni movimientos; T14 comienza ese modelado, mientras que T15–T16 siguen pendientes.

No se registran horas reales. El resultado de Actions se refiere al commit `467be4b`; el commit de documentación que lo registra no cambia código ni pruebas.

# Resultados de T13 — CRUD de recetas y componentes (PB-027/PB-028)

**Fecha de ejecución:** 02/12/2026.  
**Issue:** [#13 — Implementar CRUD de recetas y componentes](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/13).  
**Historia:** HU-I2-02. **Rama:** `feat/t13-recipe-crud`, creada desde `main` después de integrar T12.  
**Estado:** implementación en curso, pendiente de CI remota y revisión técnica; issue abierta.  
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

T13 reutiliza el esquema, modelos y migración de T12; no requiere una migración nueva. La baja física de ingredientes es intencional para la operación de mantenimiento solicitada, mientras que la receta mantiene baja lógica. No existe aún un modelo de versiones o auditoría de la composición.

## Verificaciones ejecutadas en esta sesión

Entorno local temporal, no SQLite: Python 3.12.16, Django 5.2.19, Psycopg 3.3.9 y PostgreSQL 16.2 (pgserver 0.1.4) sobre una base recién inicializada. Se aplicaron 23 migraciones.

| Comprobación | Resultado |
|---|---|
| `python manage.py migrate --noinput` en base nueva | 23 migraciones aplicadas correctamente, incluida la migración existente `recipes.0001_initial`; T13 no añade migraciones. |
| `python manage.py check` | Sin incidencias. |
| `python manage.py makemigrations --check --dry-run` | Sin cambios de migración pendientes. |
| `python manage.py test --verbosity 1` | **69/69 pruebas superadas** sobre PostgreSQL 16.2: 8 acceso, 24 catálogo/T11, 11 unidades y precisión, 17 modelo de recetas/T12 y 9 pruebas de CRUD T13. |
| GitHub Actions / Docker Compose/PostgreSQL 17.12 | [Run 46970931121](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46970931121), commit `fcd9dc46bcb0ef124c60d09dabc4cd3825c14ac9`: **69/69 pruebas superadas**, migraciones/checks limpios y endpoint de login HTTP 200. |

### Casos T13 cubiertos por pruebas

| Criterio | Prueba automatizada |
|---|---|
| Alta, listado, detalle, edición y baja lógica de recetas | `test_responsable_can_create_read_edit_and_soft_delete_recipe` |
| Añadir, modificar y retirar un ingrediente; equivalencia exacta 0,7 L = 700 ml | `test_responsable_can_add_edit_and_remove_ingredient_exactly` |
| GET de formulario utilizable, valores positivos, escala exacta y magnitud compatible | `test_invalid_component_amount_precision_and_dimension_do_not_persist` |
| Edición inválida sin cambios parciales | `test_invalid_ingredient_edit_preserves_the_persisted_component` |
| Código duplicado sin sobrescribir la receta existente | `test_duplicate_recipe_code_is_rejected_without_changing_existing_recipe` |
| Aislamiento por organización en URL/POST y protección ante una relación foránea inconsistente | `test_foreign_recipe_ids_are_hidden_and_foreign_material_is_rejected` |
| Perfil Responsable/Admin/Bartender, usuario anónimo y autorización en servidor | `test_authorization_is_enforced_server_side_for_each_profile`; `test_inactive_membership_is_denied` |
| Baja lógica conserva componentes; consultas no mutan datos de inventario | `test_soft_delete_preserves_ingredients_and_consultation_does_not_mutate_stock` |

Los formularios muestran los errores en la respuesta y no guardan ante entradas inválidas. Los escenarios inválidos comprueban que no se insertan componentes y que una edición fallida conserva sus valores originales.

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

## Estado de aceptación y límites

La implementación satisface localmente los criterios de T13 descritos en el alcance y en `docs/SPRINT_2.md`. La ejecución local no sustituye la validación del tutor ni la aceptación del estudiante. La verificación local y la de GitHub Actions/PostgreSQL 17.12 han superado la suite. Quedan pendientes la revisión técnica y la aceptación funcional; no se cierra la issue #13 ni se marca Done.

El modelo de roles para el sistema completo sigue pendiente; T13 aplica una política limitada al incremento. Las reglas entre tablas se validan por formularios/modelos y pueden omitirse mediante SQL directo o escrituras ORM masivas. La inspección defensiva evita mostrar o modificar por estas vistas un componente vinculado a una materia prima de otra organización. No se implementa inventario, saldo, preparación, consumo ni movimientos; esos asuntos continúan en T14–T16.

No se registran horas reales, pruebas de PostgreSQL 17.12 ni resultados de CI hasta disponer de sus ejecuciones observables.

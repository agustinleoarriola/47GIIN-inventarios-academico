# T9 (PB-022) — consulta parcial del catálogo

**Fecha de implementación y verificación:** 30/11/2026.  
**Issue:** [#9 — consulta parcial de materias primas](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/9).  
**Historia:** HU-I1-02. **Estado:** consulta parcial implementada y probada; revisión del estudiante pendiente. La issue permanece abierta y el PB-022 integral no se cierra.

## Alcance implementado

- `RawMaterial` persiste una materia prima ficticia por organización, con código, nombre, unidad base y estado activo.
- `CommercialPresentation` persiste la cantidad y unidad comercial de cada presentación.
- Se aplican claves foráneas, códigos únicos por organización/materia, cantidades positivas y validación previa de que la presentación y la unidad base tengan la misma magnitud.
- `seed_i1_catalog` crea de forma repetible dos muestras ficticias. Si encuentra una de ellas con unidad o cantidad divergente, informa del conflicto y no la sobrescribe.
- La vista de solo lectura consulta PostgreSQL, calcula la equivalencia con el servicio `convert_quantity` y muestra materia prima, presentación comercial, unidad base y cantidad exacta equivalente.
- Solo Responsable de barra y Administración acceden. La membresía activa determina la organización. Bartender recibe HTTP 403, el acceso anónimo redirige al login y las membresías u organizaciones inactivas no autorizan.
- La consulta filtra por la organización de la membresía; una prueba confirma que no presenta registros de otra organización.

El incremento no implementa altas, edición, baja lógica, movimientos, existencias, recetas, pedidos ni descuentos de stock. Esos alcances y el CRUD completo siguen pendientes.

## Ejecución histórica inicial de esta sesión (30/11/2026; 28 pruebas)

Entorno: Python 3.12.14, Django 5.2.19, Psycopg 3.3.9 y PostgreSQL 16.2 mediante pgserver 0.1.4. Se ejecutó la prueba sobre PostgreSQL real; no se utilizó SQLite.

```text
python manage.py makemigrations --check --dry-run
No changes detected

python manage.py migrate --noinput
Todas las migraciones aplicadas; base de pruebas limpia para el runner.

python manage.py check
System check identified no issues (0 silenced).

python manage.py seed_i1_demo
Datos de demostración listos para i1-demo.

python manage.py seed_i1_catalog
Catálogo ficticio I1 listo (dos registros idempotentes).

python manage.py test apps.access apps.units apps.catalog -v 1
Found 28 test(s).
Ran 28 tests in 1.371s
OK
```

Las pruebas cubren PT-I1-01 a PT-I1-09, persistencia y presentación de `0,7 L = 700 ml` y `0,05 L = 50 ml`, acceso por perfil, actividad de membresía/organización, aislamiento entre organizaciones, magnitudes incompatibles y rechazo de escala decimal no representable. Las ocho pruebas de `apps.access` y las ocho previas de `apps.units` también se repitieron dentro de las 28.

La consulta directa a PostgreSQL devolvió:

```text
('muestra-concentrado', '0.700000', 'L', 'numeric')
('muestra-esencia', '0.050000', 'L', 'numeric')
```

La validación de PostgreSQL Compose 17.12 sigue pendiente. Esta ejecución local utilizó PostgreSQL 16.2 con pgserver 0.1.4; no debe confundirse con el entorno Docker previsto.

## Verificación independiente posterior del tutor (30/11/2026)

El tutor principal revisó el código de T9 y ejecutó independientemente **29/29 pruebas automatizadas** sobre una base de pruebas PostgreSQL 16.2 nueva: 8 pruebas de acceso, 11 de unidades/precisión y 10 de catálogo; 22 migraciones aplicadas; `manage.py check` sin incidencias; `makemigrations --check --dry-run` sin cambios. También confirmó el rechazo de cantidades con escala excesiva en las tres rutas ORM cubiertas (creación, actualización y `bulk_create`). Estos resultados fueron comunicados por el tutor principal y no corresponden a la ejecución de ChatGPT Work.

La secuencia cronológica queda diferenciada así: primera ejecución local T9, 28 pruebas; verificación independiente posterior del tutor, 29 pruebas; verificación integrada T7, 29 pruebas y flujo real HTTP. El caso observado `Decimal("0.7000009") → Decimal("0.700001")` motivó la validación previa en `ExactDecimalField`; una precisión de columna `NUMERIC` por sí sola no valida la escala original.

## Criterios de aceptación de issue #9

| Criterio | Resultado |
|---|---|
| Materia prima ficticia persistida y consultable desde PostgreSQL | Satisfecho; carga idempotente y PT-I1-06 ejecutada |
| Vista protegida por autorización del servidor | Satisfecho para Responsable y Administración; denegación comprobada para Bartender, anónimo y membresías/organizaciones inactivas |
| El CRUD completo PB-022 permanece pendiente | Conservado; la vista no ofrece escrituras ni operaciones de inventario |

## Precisión de cantidades y límites de escritura

El tutor principal comunicó una verificación independiente del 30/11/2026: 16/16 pruebas anteriores, 20 migraciones, `check` limpio, `makemigrations --check --dry-run` limpio y sin regresiones en las ocho pruebas de acceso. Esa ejecución fue del tutor, no de esta sesión. En la inspección adicional, `MeasuredQuantity.objects.create(amount=Decimal("0.7000009"))` se almacenó como `Decimal("0.700001")`: `NUMERIC(24,6)` redondea al adaptar el valor si la aplicación no lo valida antes.

Se incorporó `ExactDecimalField`, que valida escala y rechaza `float` durante la preparación de valores del ORM. Está cubierto para creación/guardado de instancias, `objects.create()`, `QuerySet.update()` y `bulk_create()` mediante las pruebas de los caminos ORM; las presentaciones comerciales emplean el mismo campo. El servicio de conversión mantiene además su validación exacta.

La validación de dimensiones entre las dos claves foráneas es de aplicación en `CommercialPresentation.clean()`/`save()`: PostgreSQL no puede imponer directamente una regla entre filas relacionadas mediante un `CHECK` ordinario. El uso de SQL directo o de rutas de escritura que omitan la preparación normal del campo puede eludir la validación de la escala y dejar que `NUMERIC(24,6)` redondee; no se afirma cobertura para esos accesos. Cualquier futura ruta de escritura directa deberá llamar a la validación o implementar un mecanismo de base de datos diseñado para esa vía.


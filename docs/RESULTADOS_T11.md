# Resultados de T11 — CRUD de materias primas (PB-022)

**Fecha de esta ejecución:** 02/12/2026.  
**Estado:** implementación y verificaciones locales realizadas; revisión del tutor y aceptación personal pendientes. Issue [#12](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/12) permanece abierta. HU-I2-01 se mantiene en In Progress hasta revisión.  
**Commit de implementación:** [`d5aafb2`](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/d5aafb28b5d281e8f5b8569b073d3514abefbbfb). La ejecución local de 39 pruebas, migraciones y comprobaciones se realizó sobre este árbol de trabajo antes de crear el commit; CI remota de este commit, pendiente.  
**Datos:** únicamente organizaciones, nombres y códigos ficticios.

## Alcance implementado

Se reutilizan `RawMaterial` y `CommercialPresentation`, sin cambios de esquema ni migraciones. El catálogo conserva la consulta de I1 para Responsable de barra y Administración. Se habilitó para **Responsable de barra** el alta, listado, detalle, edición y baja lógica de materias primas, además del alta, edición y baja lógica de presentaciones comerciales. Administración mantiene lectura, sin permisos nuevos; Bartender continúa denegado. La autorización se valida en el servidor a partir de la membresía activa y todas las búsquedas de recursos están limitadas a la organización autorizada.

Los formularios no aceptan la organización ni la materia prima desde datos del cliente: se resuelven desde la membresía y la URL. La unidad base se selecciona al crear y no aparece en edición. La cantidad comercial exige un Decimal positivo, finito y exactamente representable con seis decimales; la unidad debe compartir magnitud con la unidad base. Los códigos únicos se validan en los formularios y las restricciones de base de datos existentes siguen siendo la última defensa ante escrituras concurrentes. La baja cambia `is_active`; conserva el registro y sus presentaciones relacionadas. El listado oculta registros inactivos y el detalle propio conserva su consulta histórica.

## Criterios de aceptación

| Criterio de HU-I2-01 / T11 | Resultado de esta ejecución | Evidencia |
|---|---|---|
| Alta, listado y consulta individual | Implementado y cubierto por pruebas | `apps/catalog/views.py`, `apps/catalog/tests.py` |
| Edición de materias primas y presentaciones | Implementada; la unidad base no puede cambiarse desde edición | formularios y pruebas de actualización |
| Baja lógica y conservación de referencias | Implementada; ambas entidades conservan su fila; la baja de materia no borra presentaciones | pruebas de baja lógica |
| Cantidades positivas, dimensión compatible y precisión decimal | Implementado; los casos no positivos, incompatibles y con exceso de escala se rechazan antes de persistir | `CommercialPresentationForm`, pruebas PT-I2-02 |
| Código único por organización para materia prima y por materia para presentación | Validación de formulario y restricciones de base de datos | pruebas de duplicados |
| Autorización de servidor | Responsable modifica; Administración solo consulta; Bartender denegado; anónimo redirigido | pruebas de perfiles |
| Aislamiento multiorganización | Acceso a identificadores de otra organización devuelve 404 y no altera los registros | prueba de aislamiento |
| Evitar inconsistencias de unidad base | Unidad base no se ofrece en el formulario de edición | prueba de inmutabilidad |

La cobertura no representa cierre de PB-022 completo ni aceptación del estudiante/tutor.

## Verificación ejecutada

**Entorno local:** Python 3.12.14, Django 5.2.19, psycopg 3.3.9 y PostgreSQL 16.2 mediante pgserver 0.1.4. La base local de verificación fue nueva; se aplicaron las 22 migraciones disponibles. Docker no está instalado en este entorno.

| Comprobación | Resultado observado |
|---|---|
| `python -m pip check` | Sin dependencias rotas |
| `python manage.py migrate --noinput` | 22 migraciones aplicadas correctamente en base PostgreSQL nueva |
| `python manage.py check` | Sin incidencias |
| `python manage.py makemigrations --check --dry-run` | Sin cambios de migración pendientes |
| `python manage.py test --verbosity 1` | 39/39 pruebas superadas: 8 acceso, 11 unidades/precisión y 20 catálogo (10 de regresión I1 + 10 de T11) |

Las 29 pruebas de la línea base de I1 están incluidas y pasaron en esta ejecución. PT-I2-01 y PT-I2-02 se cubren con pruebas automatizadas en `apps/catalog/tests.py` sobre PostgreSQL 16.2. No se afirma una comprobación manual por navegador en esta sesión.

### Incidencias detectadas y corregidas antes del resultado final

Una ejecución inicial encontró que códigos repetidos podían alcanzar la restricción de base y provocar una excepción en lugar de un error de formulario. Se incorporaron validaciones explícitas en los formularios y se añadieron pruebas. También se detectó que el listado no mostraba materias primas sin presentaciones activas; ahora se muestran con el estado «Sin presentaciones activas». La suite final de 39 pruebas pasó tras ambas correcciones.

## Reproducibilidad

Con Python 3.12, PostgreSQL disponible y las variables de entorno configuradas según `.env.example`:

~~~sh
python -m pip install -r requirements.txt
python manage.py migrate --noinput
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --verbosity 2
python manage.py seed_i1_demo
python manage.py seed_i1_catalog
python manage.py runserver
~~~

Las cuentas de demostración se generan con contraseñas aleatorias que el comando informa al ejecutarse; no se incluyen en este documento ni en el repositorio.

## Pendiente

- Ejecutar la validación del flujo en PostgreSQL 17.12 mediante Docker Compose o GitHub Actions. En esta sesión no se pudo ejecutar Docker localmente.
- Revisión del tutor principal y aceptación personal; mantener #12 abierta.
- Capturas visuales de las pantallas de CRUD, si se dispone de un navegador que alcance el servidor local.
- El alcance integral de PB-022 continúa pendiente fuera de este incremento.

No se registran horas reales de trabajo. Las 3 h de la issue son una estimación aprobada, no una medición de esta ejecución.

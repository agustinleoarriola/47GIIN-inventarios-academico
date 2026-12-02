# Resultados de T11 — CRUD de materias primas (PB-022)

**Fecha de esta ejecución:** 02/12/2026.
**Estado:** aceptada funcionalmente por el estudiante el 02/12/2026 tras la revisión independiente sobre `028aefa`; integrada en `main` y cerrada. La issue [#12](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/12) está cerrada y HU-I2-01/T11 están en Done.
**Revisión independiente recibida:** el tutor verificó el commit `69ba2d7` sobre una base nueva PostgreSQL 16.2 (39/39 pruebas, sin incidencias Django ni migraciones pendientes) y reprodujo dos defectos de límites, descritos abajo.
**Commits correctivos publicados:** [`34a98d7`](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/34a98d714870678d15416f694262bdbc4865c2f8) (validación canónica y límites de conversión) y [`ae21681`](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/ae21681ee7c3d9f6e15bc05d5a6699220d6bea09) (lecturas seguras de datos históricos no representables), ambos con `refs #12`.
**Estado a la fecha de esta revisión:** aceptación funcional expresa recibida el 02/12/2026; PR #18 integrada y issue #12 cerrada. La revisión técnica del tutor está documentada más abajo.
**Datos:** únicamente organizaciones, nombres y códigos ficticios.

## Alcance implementado

Se reutilizan `RawMaterial` y `CommercialPresentation`, sin cambios de esquema ni migraciones. El catálogo conserva la consulta de I1 para Responsable de barra y Administración. Se habilitó para **Responsable de barra** el alta, listado, detalle, edición y baja lógica de materias primas, además del alta, edición y baja lógica de presentaciones comerciales. Administración mantiene lectura, sin permisos nuevos; Bartender continúa denegado. La autorización se valida en el servidor a partir de la membresía activa y todas las búsquedas de recursos están limitadas a la organización autorizada.

Los formularios no aceptan la organización ni la materia prima desde datos del cliente: se resuelven desde la membresía y la URL. La unidad base solo puede ser canónica (`is_base=True`), validada en formulario y en `RawMaterial.clean()`/`save()`. No aparece en edición. La cantidad comercial exige un Decimal positivo, finito y exactamente representable con seis decimales; la unidad debe compartir magnitud con la unidad base y su equivalencia calculada con `convert_quantity` debe ser representable antes de persistir. Los códigos únicos se validan en los formularios y las restricciones de base de datos existentes siguen siendo la última defensa ante escrituras concurrentes. La baja cambia `is_active`; conserva el registro y sus presentaciones relacionadas. El listado oculta registros inactivos y el detalle propio conserva su consulta histórica.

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
| Unidad base canónica | El selector solo ofrece `is_base=True`; la validación del modelo también rechaza L como base | pruebas de formulario y modelo |
| Equivalencia comercial representable | Se valida con `convert_quantity` antes de guardar; alta/edición rechazan desbordamiento sin persistir | pruebas de límites en creación y edición |
| Lecturas seguras de filas antiguas | Catálogo y detalle devuelven 200 y muestran aviso si una fila heredada no se puede convertir | prueba de registros preexistentes inválidos |

La cobertura no representa cierre del alcance integral de PB-022; la aceptación de T11 se registra en la actualización de estado al final de este documento.

## Verificación ejecutada

**Entorno local:** Python 3.12.14, Django 5.2.19, psycopg 3.3.9 y PostgreSQL 16.2 mediante pgserver 0.1.4. La base local de verificación fue nueva; se aplicaron las 22 migraciones disponibles. Docker no está instalado en este entorno.

| Comprobación | Resultado observado |
|---|---|
| `python -m pip check` | Sin dependencias rotas |
| `python manage.py migrate --noinput` | 22 migraciones aplicadas correctamente en base PostgreSQL nueva |
| `python manage.py check` | Sin incidencias |
| `python manage.py makemigrations --check --dry-run` | Sin cambios de migración pendientes |
| `python manage.py test --verbosity 1` | 43/43 pruebas superadas: 8 acceso, 11 unidades/precisión y 24 catálogo (10 de regresión I1 + 14 de T11) |

Las 29 pruebas de la línea base de I1 están incluidas y pasaron en ambas ejecuciones. PT-I2-01 y PT-I2-02 se cubren con pruebas automatizadas en `apps/catalog/tests.py` sobre PostgreSQL 16.2. La ejecución GitHub Actions/PostgreSQL 17.12 para el commit `ae21681` concluyó con éxito; se registra abajo. Se intentó comprobar el flujo con Chromium local, pero no arrancó: el lanzador `/usr/bin/chromium` apunta a un binario ausente (`/usr/lib/chromium/chromium`). No se generaron capturas PNG ni se declara una comprobación manual de navegador.

### Validación CI en PostgreSQL 17.12

La verificación anterior en el run 46900160289 cubrió el commit previo a estos defectos. Para el commit correctivo `ae21681ee7c3d9f6e15bc05d5a6699220d6bea09`, GitHub Actions completó el [run 46903506528](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46903506528) con éxito en `postgres:17.12-bookworm`: 43/43 pruebas superadas, migraciones aplicadas, `manage.py check` sin incidencias y `makemigrations --check --dry-run` sin cambios. La conclusión corresponde al workflow y al commit indicados.

### Revisión independiente y defectos adicionales

El tutor informó que, pese a la revisión anterior 39/39 del commit `69ba2d7`, pudo reproducir dos defectos: el formulario aceptaba L como unidad base aunque `is_base=False`, y permitía cantidades cuya equivalencia excedía el rango representable, provocando HTTP 500 en detalle/listado. Son observaciones independientes del tutor, no resultados de esta sesión.

Las correcciones limitan el selector a `is_base=True` y validan también la regla en el modelo; `CommercialPresentation.clean()` reutiliza `convert_quantity` y convierte errores de conversión en `ValidationError` comprensibles. Los formularios muestran el error y rechazan antes de persistir. Las páginas de catálogo/detalle detectan presentaciones históricas que no se convierten y muestran un aviso sin responder 500. Las nuevas pruebas cubren alta, edición, ausencia de persistencia y lecturas seguras de filas inválidas preexistentes.

### Incidencias anteriores detectadas y corregidas

Una ejecución inicial encontró que códigos repetidos podían alcanzar la restricción de base y provocar una excepción en lugar de un error de formulario. Se incorporaron validaciones explícitas en los formularios y se añadieron pruebas. También se detectó que el listado no mostraba materias primas sin presentaciones activas; ahora se muestran con el estado «Sin presentaciones activas». La suite final de esta revisión correctiva pasó con 43 pruebas tras estas correcciones.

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

- Docker Compose local no está instalado en este entorno; la validación equivalente solicitada se completó en GitHub Actions con Docker Compose y PostgreSQL 17.12.
- GitHub Actions validó el merge commit `1b53380` en PostgreSQL 17.12: 43/43 pruebas, migraciones y `check` satisfactorios; run [46906860820](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46906860820).
- Capturas visuales de las pantallas CRUD: pendientes. Chromium local no pudo arrancar porque falta `/usr/lib/chromium/chromium`; no se generaron imágenes.
- El alcance integral de PB-022 continúa pendiente fuera de este incremento.

No se registran horas reales de trabajo. Las 3 h de la issue son una estimación aprobada, no una medición de esta ejecución.


## Revisión técnica independiente de T11 — commit 028aefa

El revisor comunicó una nueva ejecución independiente sobre una base PostgreSQL 16.2 nueva: 43/43 pruebas automatizadas superadas, 22 migraciones aplicadas, `manage.py check` sin incidencias y `makemigrations --check --dry-run` sin cambios. Confirmó las dos correcciones anteriores, el rechazo sin persistencia de altas/ediciones con equivalencias no representables, la conservación de los datos previos ante edición inválida y respuestas HTTP 200 para filas heredadas problemáticas. Estos resultados son del revisor.

El estudiante comunicó aceptación funcional expresa el 02/12/2026. La PR [#18](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/18) se integró en `main` con merge commit [`1b53380`](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/1b5338017eea19b6ac4efbbbe5915abae55ce297). Después del merge se aplicaron 22 migraciones sobre PostgreSQL 16.2 temporal y se repitieron 43/43 pruebas; `manage.py check` no detectó incidencias y `makemigrations --check --dry-run` no encontró cambios. GitHub Actions sobre el merge commit en PostgreSQL 17.12 aplicó las migraciones, pasó `check`, `makemigrations --check --dry-run` y 43/43 pruebas (run [46906860820](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46906860820)). Issue #12 cerrada y HU-I2-01/T11 actualizadas a Done.

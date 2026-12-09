# Resultados T18 — gestión de datos generales de organización

**Issue:** [#25 — PB-021](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/25)  
**Historia:** HU-I3-01. **Estimación aprobada:** 3 h (previsión, no tiempo trabajado).  
**Inicio efectivo registrado:** 09/12/2026, después de integrar la planificación mediante PR #36.  
**Línea base conservada:** 10–23/12/2026. El inicio efectivo del trabajo se registra con su fecha real; no modifica la línea base.  
**Rama:** `feature/t18-organization-crud`.  
**Estado:** implementación en curso, con verificación automatizada satisfactoria en Actions; pendiente de revisión y aceptación independiente. Issue abierta, estado de Projects In Progress. No se declara T18 Done.

## Alcance implementado

- Reutiliza `Organization` de I1. El código técnico permanece estable y el nombre visible es editable.
- Ofrece listado y detalle limitados a organizaciones activas con membresía activa del usuario.
- Responsable y Administración pueden consultar su organización; solo Administración con membresía activa en esa misma organización puede editar el nombre o desactivarla.
- El alta requiere el permiso global Django `access.create_organization` (capacidad funcional `organization.create`). Una membresía o perfil no lo concede. El alta no genera membresías ni perfiles.
- La baja es lógica (`is_active=False`). La interfaz, el modelo y el QuerySet impiden el borrado ordinario; se conservan claves y registros históricos.
- Las URL y POST de organizaciones ajenas quedan fuera del queryset autorizado.

La tarea no implementa CRUD de proveedores, datos de reposición, alta/asignación de membresías, ni el resto de I3. Las verificaciones de conservación se limitan a membresía, materia prima, receta, ingrediente y movimiento de inventario; no se atribuye cobertura de T19–T28.

## Criterios y estado de verificación

| Criterio | Implementación | Evidencia automatizada | Estado |
|---|---|---|---|
| Reutilizar Organization y mantener identificador técnico | Modelo existente; edición solo del nombre visible | Prueba de estabilidad del código y relaciones | Verificado en suite Actions |
| Listar y consultar solo organizaciones autorizadas | Membresía activa, organización activa, perfiles Responsable/Administración | Pruebas de listado/detalle y aislamiento | Verificado en suite Actions |
| Editar/desactivar solo como Administración de esa organización | Comprobación en servidor y POST | Pruebas Responsable denegado, Admin permitido y membresía inactiva denegada | Verificado en suite Actions |
| Alta mediante autorización global explícita | Permiso de modelo `access.create_organization` | Prueba de denegación sin permiso y alta sin membresía automática | Verificado en suite Actions |
| No crear acceso automáticamente | Sin escritura en OrganizationMembership en alta | Aserciones de membresías ausentes | Verificado en suite Actions |
| No borrar físicamente; conservar referencias | Métodos delete de instancia/QuerySet bloqueados; desactivación lógica | Pruebas de referencias a membership, catálogo, receta e inventario | Verificado en suite Actions |
| Compatibilidad de I1/I2 | Migración de permiso; datos y relaciones existentes sin alteración | Migraciones y suite completa sobre base temporal nueva | Verificado en suite Actions; instalaciones existentes no alteradas |

## Comprobaciones de esta sesión

Entorno de trabajo: Python 3.12.14 en `.venv`; Django 5.2.19; psycopg 3.3.9. Docker y `psql` no están instalados. Se instaló pgserver 0.1.4, pero el entorno restringe la creación de sockets Unix requerida por el servidor, por lo que no se pudo iniciar PostgreSQL.

| Comprobación | Resultado real |
|---|---|
| `python manage.py check` | 0 incidencias. |
| `python manage.py makemigrations --check --dry-run` | Sin cambios de migración pendientes; Django avisó que no pudo comprobar el historial aplicado porque no había servidor PostgreSQL. |
| `python -m compileall -q apps config` | Correcto. |
| `python manage.py test --verbosity 1` local | Django descubrió 122 pruebas (115 previas + 7 nuevas), pero no llegó a ejecutarlas: conexión PostgreSQL rechazada en `127.0.0.1:5432` al crear la base de pruebas. |
| GitHub Actions — PostgreSQL 17.12 | [Run 48405410903](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48405410903), commit `cd6a0c21e6ea9f618e92d1a702ddb106c57194ee`: workflow completo satisfactorio; pasos de instalación, configuración, migraciones, Django check, verificación de migraciones, suite de pruebas, arranque y HTTP login terminaron correctamente. La ejecución cubre las 122 pruebas descubiertas. |
| Capturas visuales I1 | [Run 48405410841](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48405410841): satisfactorio; valida los flujos visuales previos de I1 y no constituye una prueba específica de la UI de organización de T18. |

Comandos reproducibles usados (requieren PostgreSQL accesible):

~~~sh
python manage.py migrate --noinput
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --verbosity 2
~~~

**Commit de implementación:** [`cd6a0c2`](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/cd6a0c21e6ea9f618e92d1a702ddb106c57194ee).  
**Pull Request:** [#38 — T18 gestión de organización](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/38), abierta para revisión técnica.  
**Resultados de Actions:** ejecución verificada arriba. La aceptación personal/técnica y el cierre de T18 siguen pendientes.

## Límites de protección

Las vistas restringen consultas y escrituras ordinarias en el servidor. `Organization.code` no puede cambiarse mediante `save()`, `QuerySet.update()` ni `bulk_update()` ordinarios; borrar físicamente tampoco está permitido por las operaciones ORM habituales. No se afirma protección frente a SQL directo, `bulk_create`, acceso administrativo privilegiado u otras vías que eviten estos métodos de Python.

## Revisión correctiva previa a la aceptación — pendiente de Actions

El 09/12/2026 se incorporaron regresiones a raíz de la revisión independiente de la PR #38:

- El alta requiere una asignación directa e individual de `access.create_organization` en `user_permissions`. La pertenencia a una organización, el perfil Administración, un grupo con ese permiso y el estado de superusuario por sí solos no autorizan la acción. La interfaz oculta el enlace y la ruta deniega GET/POST sin la asignación directa.
- Se verifica la estabilidad de `Organization.code` en `save()`, `QuerySet.update()` y `bulk_update()`; la prueba confirma que el valor persistido no cambia.
- Se agregaron casos de aislamiento para Administración de otra organización, GET y POST directos, membresías inactivas y organización inactiva.
- Una prueba `TransactionTestCase` crea datos relacionados de I1/I2, revierte únicamente la migración de metadatos de permiso de `access.0002` a `access.0001`, vuelve a migrar y compara identificadores, asociaciones y cantidades de organización, membresía, materia prima, receta, ingrediente y movimiento.
- Las pruebas HTTP también comprueban que una cuenta autorizada sin membresía llega al formulario después del login, puede abrirlo y no recibe una membresía automáticamente.

En esta sesión no se ejecutó PostgreSQL localmente: el `.venv` presente contiene un enlace al intérprete `/home/agent/...` que no existe en este entorno; tampoco está disponible `psql` ni Docker. `python3 -m compileall -q apps config` y `git diff --check` finalizaron correctamente. La ejecución completa de PostgreSQL y la validación HTTP reproducible quedan pendientes del workflow de GitHub Actions disparado por el commit correctivo. No se atribuye aquí un resultado de pruebas todavía no observado.

Limitación conocida: las defensas de `Organization.code` son para operaciones ORM documentadas; SQL directo puede eludirlas. La compatibilidad de datos existentes se verifica por la prueba de migración, pero esta prueba no sustituye una copia/restauración de una instalación personal de producción.

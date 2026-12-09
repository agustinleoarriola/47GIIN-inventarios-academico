# Resultados T18 — gestión de datos generales de organización

**Issue:** [#25 — PB-021](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/25)  
**Historia:** HU-I3-01. **Estimación aprobada:** 3 h (previsión, no tiempo trabajado).  
**Inicio efectivo registrado:** 09/12/2026, después de integrar la planificación mediante PR #36.  
**Línea base conservada:** 10–23/12/2026. El inicio efectivo del trabajo se registra con su fecha real; no modifica la línea base.  
**Rama:** `feature/t18-organization-crud`.  
**Estado:** implementación en curso y pendiente de revisión independiente; issue abierta. No se declara T18 Done.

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
| Reutilizar Organization y mantener identificador técnico | Modelo existente; edición solo del nombre visible | Prueba de estabilidad del código y relaciones | Implementado; ejecución pendiente |
| Listar y consultar solo organizaciones autorizadas | Membresía activa, organización activa, perfiles Responsable/Administración | Pruebas de listado/detalle y aislamiento | Implementado; ejecución pendiente |
| Editar/desactivar solo como Administración de esa organización | Comprobación en servidor y POST | Pruebas Responsable denegado, Admin permitido y membresía inactiva denegada | Implementado; ejecución pendiente |
| Alta mediante autorización global explícita | Permiso de modelo `access.create_organization` | Prueba de denegación sin permiso y alta sin membresía automática | Implementado; ejecución pendiente |
| No crear acceso automáticamente | Sin escritura en OrganizationMembership en alta | Aserciones de membresías ausentes | Implementado; ejecución pendiente |
| No borrar físicamente; conservar referencias | Métodos delete de instancia/QuerySet bloqueados; desactivación lógica | Pruebas de referencias a membership, catálogo, receta e inventario | Implementado; ejecución pendiente |
| Compatibilidad de I1/I2 | Migración únicamente de opciones de permiso; sin cambio de tablas/datos | Migración nueva y suite completa | Pendiente de PostgreSQL/GitHub Actions |

## Comprobaciones de esta sesión

Entorno de trabajo: Python 3.12.14 en `.venv`; Django 5.2.19; psycopg 3.3.9. Docker y `psql` no están instalados. Se instaló pgserver 0.1.4, pero el entorno restringe la creación de sockets Unix requerida por el servidor, por lo que no se pudo iniciar PostgreSQL.

| Comprobación | Resultado real |
|---|---|
| `python manage.py check` | 0 incidencias. |
| `python manage.py makemigrations --check --dry-run` | Sin cambios de migración pendientes; Django avisó que no pudo comprobar el historial aplicado porque no había servidor PostgreSQL. |
| `python -m compileall -q apps config` | Correcto. |
| `python manage.py test --verbosity 1` | Django descubrió 122 pruebas (115 previas + 7 nuevas), pero no llegó a ejecutarlas: conexión PostgreSQL rechazada en `127.0.0.1:5432` al crear la base de pruebas. No se afirma que hayan pasado. |
| Migración/base PostgreSQL y suite | Pendiente de GitHub Actions con PostgreSQL 17.12. |

Comandos reproducibles usados (requieren PostgreSQL accesible):

~~~sh
python manage.py migrate --noinput
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --verbosity 2
~~~

**Commit de implementación:** se completa tras crear el commit de rama.  
**Pull Request:** se enlaza cuando GitHub la cree.  
**Resultados de Actions:** pendientes; se añadirán con el identificador real del workflow.

## Límites de protección

Las vistas restringen consultas y escrituras ordinarias en el servidor. La protección ORM impide `Organization.delete()` y `OrganizationQuerySet.delete()`, pero SQL directo o una operación masiva que evite los métodos del modelo puede eludir validaciones de Python. El acceso a base de datos debe limitarse a la aplicación; una futura capa de base de datos puede reforzar prohibiciones si PB-021 o una revisión lo exige.

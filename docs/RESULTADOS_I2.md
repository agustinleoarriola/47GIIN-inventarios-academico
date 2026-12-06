# Resultados de la verificación integrada de I2 — T17

**Fecha de ejecución:** 03/12/2026. **Tarea:** [T17, issue #11](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/11). **Rama:** `test/t17-integrated-verification`, creada desde el `main` actualizado tras la aceptación de T16. **Base:** `1bb710f3f499fa38e28af77d3f273fd99858cce8`. **Commit de código verificado:** `2ac1a849fecf4db277a8b333575acc595faab6b4`. **Último commit de la PR antes de integración:** `25f3a2ce6b814726e9191a28db5a6f23377601cf`. **Merge commit en main:** `1c670010a61e627f360d0bfd2e12fbcee341a6bc`. **Verificación posintegración:** [Actions run 47644612031](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47644612031), satisfactorio en PostgreSQL 17.12: 115/115 pruebas (4,882 s), 31 migraciones en base principal y 31 en base de pruebas, `pip check`, `manage.py check` y `makemigrations --check --dry-run` limpios, seed reproducible y HTTP 200. **PR:** [#24](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/24), integrada. **Estado de T17:** Done; issue #11 cerrada. HU-I2-03 aceptada dentro del alcance I2.

## Revisión técnica y funcional independiente

El tutor principal comunicó una revisión independiente del commit `05c76d3` sobre PostgreSQL 16.2: 115/115 pruebas superadas, 31 migraciones, dependencias correctas, `manage.py check` sin incidencias y ninguna migración pendiente. También confirmó GitHub Actions satisfactorio con PostgreSQL 17.12. Estos resultados pertenecen a la ejecución del tutor y no se atribuyen a la sesión local descrita arriba.

La comprobación funcional HTTP independiente registró dos cócteles ficticios. Se descontaron exactamente 140 ml de concentrado y 10 ml de esencia; los saldos finales comunicados fueron 1860 ml y 490 ml. La repetición de la misma solicitud no duplicó consumos. Una solicitud que excedía las existencias fue rechazada sin alterar saldos, y se verificaron los permisos por perfil. La vista de detalle de una preparación muestra los consumos y sus referencias históricas; no presenta el saldo restante. Para consultar saldos se utiliza el comando de solo lectura `python manage.py show_i2_demo_stock`.


## Validación funcional personal en macOS y aceptación

El estudiante comunicó que completó personalmente la validación el **06/12/2026** en su Mac, sobre una instalación independiente de I2 con PostgreSQL 17.12 y Django 5.2.19. Se aplicaron 31 migraciones; la suite terminó con **115/115 pruebas en 5,885 segundos**; `manage.py check` no detectó incidencias y `makemigrations --check --dry-run` no encontró migraciones pendientes.

Resultados funcionales comunicados por el estudiante:

- Consultó el catálogo y creó la materia prima ficticia `demo-jarabe`.
- Consultó recetas y la composición de sus ingredientes.
- Confirmó que solo el perfil autorizado puede registrar preparaciones.
- Con el usuario Bartender registró dos cócteles: el inventario descontó exactamente 140 ml de concentrado y 10 ml de esencia. `show_i2_demo_stock` devolvió saldos de **1.860 ml** y **490 ml**.
- El intento de preparar 100 cócteles fue rechazado por existencias insuficientes y ambos saldos permanecieron iguales.

Esta ejecución personal se distingue tanto de la revisión técnica independiente del tutor sobre `05c76d3` como del workflow de GitHub Actions. La revisión del tutor verificó independientemente idempotencia, concurrencia e integridad transaccional; Actions comprobó la suite con PostgreSQL 17.12.

| Historia | Resultado de aceptación en el alcance de I2 | Evidencia registrada |
|---|---|---|
| HU-I2-01 — Gestión de materias primas | Aceptada en el alcance de I2; consulta y alta ficticia comprobadas personalmente. | T11 aceptada previamente; validación personal del 06/12/2026. |
| HU-I2-02 — Gestión de recetas | Aceptada en el alcance de I2; consulta de recetas y composición comprobadas personalmente. | T12 y T13 aceptadas previamente; validación personal del 06/12/2026. |
| HU-I2-03 — Preparaciones y consumos | Aceptada por el estudiante el 06/12/2026 dentro del alcance I2; descuento exacto y rechazo atómico por insuficiencia comprobados personalmente. | Validación personal, resultados independientes de T17 y pruebas PT-I2-06–11. |

La aceptación de estas historias se limita a los criterios y funcionalidades implementados en I2; no declara completados los elementos PB relacionados en su alcance integral. La línea base y las estimaciones originales se conservan; no se registran horas efectivas.

## Cierre efectivo de I2

El estudiante aceptó T17 el **06/12/2026** tras su validación funcional personal. La PR #24 se integró en `main` mediante el merge commit `1c670010a61e627f360d0bfd2e12fbcee341a6bc`; la suite posintegración volvió a pasar en Actions run `47644612031`, y la issue #11 se cerró. El cierre efectivo de I2 se registra el **06/12/2026**. Esta fecha refleja el cierre real del incremento y no modifica la línea base de planificación ni las fechas originales del Sprint 2.

## Alcance verificado y limitación del incremento

La comprobación cubre los criterios de I2 definidos para T11–T17, sobre la aplicación Django y PostgreSQL. Es una verificación del incremento implementado, no una declaración de cumplimiento integral de PB-007, PB-008, PB-010, PB-019–PB-032, PB-041–PB-043 o PB-046 ni del alcance global aprobado. Proveedores, compras, solicitudes de reposición y otros módulos globales continúan fuera de I2.

## Entorno y comandos

| Dato | Resultado observado |
|---|---|
| Python | 3.12.16 en la sesión local; CI usa 3.12.14. |
| Django / Psycopg | Django 5.2.19; Psycopg 3.3.9. |
| PostgreSQL local | PostgreSQL real 16.2, instalado mediante pgserver; base `i2_t17` inicializada vacía para la verificación. |
| PostgreSQL CI | PostgreSQL 17.12 con la configuración Docker Compose del repositorio; Actions T17 [run 47024120084](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47024120084), commit `2ac1a849`, satisfactorio. |
| Dependencias | `python -m pip check`: sin dependencias rotas. |
| Migraciones | 31 aplicadas en la base local limpia; conteo de `django_migrations`: 31. Actions también aplicó 31 a su base principal y 31 a la base de pruebas. |
| Configuración | `python manage.py check`: sin incidencias localmente y en Actions. |
| Estado de modelos | `python manage.py makemigrations --check --dry-run`: no detectó cambios pendientes localmente ni en Actions. |
| Suite | 115/115 pruebas superadas en la rama T17, PostgreSQL 16.2 y en Actions PostgreSQL 17.12; incluye las 113 de regresión de I1/T11–T16 y dos pruebas T17 (concurrencia de recetas distintas y siembra reproducible). |

Comandos usados en una base local vacía (variables de entorno temporales; no se guardaron secretos):

```sh
python -m pip check
python manage.py migrate --noinput
python manage.py check
python manage.py makemigrations --check --dry-run
psql "$DATABASE_URL" -Atc 'SELECT version(); SELECT count(*) FROM django_migrations;'
python manage.py test --verbosity 1
```

Docker no estaba instalado/disponible localmente, por lo que la ejecución directa de Docker Compose no se pudo repetir desde esta sesión. El flujo posmerge de `main` en [run 47022291202](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47022291202) y el Actions específico de T17 en [run 47024120084](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47024120084) levantaron `postgres:17.12-bookworm`, validaron `docker compose config`, aplicaron 31 migraciones en cada base, ejecutaron 115 pruebas en la rama T17 y obtuvieron HTTP 200 al iniciar el servidor. El run T17 terminó satisfactoriamente.

## Resultados de pruebas de aceptación

| Caso | Resultado y cobertura observada |
|---|---|
| PT-I2-01 — CRUD de materias primas | Cubierto por los casos `apps.catalog.tests` de alta, consulta, edición, baja lógica, restricciones de formulario, conservación de referencias y ausencia de cambios ante errores. |
| PT-I2-02 — presentaciones, cantidades y conversiones | Cubierto por pruebas de presentación de catálogo, validación de magnitudes, escala exacta y rechazo de conversión no representable; `apps.units.tests` verifica aritmética Decimal y persistencia NUMERIC. |
| PT-I2-03 — CRUD de recetas e ingredientes | Cubierto por `apps.recipes.tests`: autorización por perfil, altas/consultas/ediciones/bajas lógicas, mantenimiento de ingredientes, duplicados, dimensión, precisión y aislamiento. |
| PT-I2-04 — lectura de receta sin efecto en existencias | `test_read_only_recipe_does_not_change_movements_or_balances`, `test_recipe_read_and_edit_do_not_change_movement_or_balance` y prueba de consulta de recetas con saldos/movimientos preservados. |
| PT-I2-05 — carga inicial de existencias | Comando `seed_i2_initial_stock` verificado idempotente; pruebas de movimiento inicial, recuperación exacta, saldo derivado y referencia repetida sin duplicado. |
| PT-I2-06 — preparación, conversiones y consumos sucesivos | Pruebas de una/múltiples unidades producidas, ingredientes convertidos a unidad base, snapshots y movimientos vinculados; consumos decimales sucesivos de 0,1 ml vacían 0,3 ml exactamente. |
| PT-I2-07 — atomicidad | Fallo inducido al registrar una línea confirma rollback completo de preparación, snapshots y movimientos; stock insuficiente en recetas de varios ingredientes tampoco deja descuentos parciales. |
| PT-I2-08 — duplicados/idempotencia | Repetición secuencial y simultánea de la misma clave no duplica el consumo; clave con payload diferente se rechaza sin modificar el historial. |
| PT-I2-09 — autorización, tenant y stock | Pruebas verifican Bartender limitado a preparar, permisos del Responsable en mantenimiento, denegación a perfiles no autorizados, membresía/organización inactivas y aislamiento de registros ajenos. Stock insuficiente deja saldos y conteos originales. |
| PT-I2-10 — regresión integral | Suite completa de 115 pruebas sobre PostgreSQL 16.2. El flujo posmerge de `main` validó instalación, Compose, PG 17.12, migraciones, checks, suite de 113 pruebas y arranque HTTP 200. |
| PT-I2-11 — concurrencia por últimas existencias | La prueba T16 existente usa dos conexiones independientes para dos solicitudes distintas sobre una receta. T17 añade `test_pt_i2_11_shared_material_serializes_two_different_recipes`: dos recetas distintas, una materia prima compartida y 500 ml; compiten dos conexiones PostgreSQL independientes por 500 ml cada una. Solo una preparación/snapshot/movimiento de consumo se confirma; la otra solicitud se rechaza por insuficiencia y el saldo queda en 0 ml. |

Las pruebas nuevas T17 también pasaron en PostgreSQL 17.12 mediante el Actions de la rama (115/115). El commit exacto verificado en ambas versiones es `2ac1a849fecf4db277a8b333575acc595faab6b4`; el [run 47024120084](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47024120084) concluyó correctamente.

## Revisión de criterios por tarea e historia

| Elemento | Diseño | Implementación / verificación actual | Aceptación y límite |
|---|---|---|---|
| T11 / HU-I2-01 — materias primas | Reglas de organización, unidad base y presentaciones documentadas. | CRUD, baja lógica, validaciones de escala, permisos y aislamiento integrados; verificados antes y después de T16. | T11 aceptada; alcance completo de PB-022 no declarado. |
| T12 — modelo receta/ingredientes | Modelo y relaciones documentados. | Restricciones, compatibilidad, precisión, asociación histórica y aislamiento integrados y probados. | Aceptada; no supone terminar PB-008 completo. |
| T13 / HU-I2-02 — mantenimiento de recetas | Criterios de edición y composición definidos. | CRUD y permisos/aislamiento, errores visibles, operaciones inválidas sin mutación y lecturas sin consumo verificados. | T13 aceptada; PB-027/PB-028 se completan solo en alcance de I2. |
| T14 — movimientos y stock | Libro inmutable y saldo derivado documentados. | Stock inicial idempotente, restricciones dimensionales, consultas de saldo y aislamiento verificados. | T14 aceptada; no se declara cerrado PB-010/PB-026 en su totalidad. |
| T15 / HU-I2-03 — preparar y consumir | Transacción y snapshots históricos diseñados. | Consumos exactos, actor, movimientos, atomicidad, permisos Bartender e inmutabilidad verificados. | T15 aceptada. |
| T16 — duplicados e insuficiencia | Idempotencia y bloqueos deterministas documentados. | Replay, payload distinto, rollback, insuficiencia simple/múltiple y concurrencia PostgreSQL; además, el tutor probó dos recetas sobre materia compartida. | T16 aceptada e integrada; PR #23 e issue #17 cerradas. |
| T17 — integración/evidencias | Matriz PT-I2-01–11 y modelo I2 documentados. | Tutor: 115/115 sobre `05c76d3`; estudiante: 115/115 en 5,885 s sobre PostgreSQL 17.12 en Mac y validación HTTP/funcional el 06/12; Actions posintegración [47644612031](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47644612031): 115/115 en 4,882 s sobre PostgreSQL 17.12, 31 migraciones, checks limpios y HTTP 200. | Done; PR #24 integrada en `1c67001`; issue #11 cerrada. HU-I2-03 aceptada y Done dentro del alcance I2. |
| HU-I2-01 | CRUD, compatibilidad, autorización y aislamiento. | Cubierto por el alcance implementado de T11 y pruebas de catálogo. | Aceptada en el alcance de I2; no equivale a todo PB-022. |
| HU-I2-02 | CRUD, composición y consulta sin cambiar existencias. | Cubierto por T12/T13 y pruebas de receta/modelo/inventario. | Aceptada en el alcance de I2; no equivale a cerrar PB-008, PB-027 o PB-028 íntegros. |
| HU-I2-03 | Preparación transaccional, descuento, idempotencia, insuficiencia, aislamiento y trazabilidad. | Cubierto por T14–T16 y validación personal integrada; el tutor verificó independientemente idempotencia, transacciones y concurrencia. | Aceptada y Done en el alcance funcional de I2 el 06/12/2026. |

## Datos ficticios y demostración en navegador

Se añadió el comando idempotente `python manage.py seed_i2_demo`, que crea solo la receta ficticia «Cóctel académico ficticio» con dos materias primas de muestra existentes. Se comprobó dos veces en la base nueva; mantuvo una única receta, los mismos ingredientes y cantidades, y no creó movimientos ni cambió saldos. La prueba automatizada `test_seed_i2_demo_is_idempotent_and_does_not_change_stock` valida ese comportamiento.

En una instalación local limpia, después de configurar `.env` y migrar:

```sh
python manage.py seed_i1_demo
python manage.py seed_i1_catalog
python manage.py seed_i2_initial_stock
python manage.py seed_i2_demo
python manage.py runserver
```

`seed_i1_demo` imprime las contraseñas aleatorias una sola vez cuando crea las tres cuentas; no se escriben en Git. Guardar la salida localmente de forma privada para la demo. Las rutas principales son `/accounts/login/`, `/catalogo/`, `/recetas/`, `/preparaciones/` y el formulario de alta `/preparaciones/alta/`. Para registrar una preparación, iniciar sesión con la cuenta ficticia Bartender y usar la receta «Cóctel académico ficticio». El detalle `/preparaciones/<uuid>/` presenta la preparación, los consumos y las referencias asociadas; no muestra saldos restantes. Consultar los saldos con `python manage.py show_i2_demo_stock`. Reiniciar la carga de stock inicial en una base usada no repone inventario ni borra historia; la carga se limita a detectar si esas referencias ya existen.

### Actualizar una instalación local de I1 a I2 en macOS, conservando I1

La forma de preservar el entorno I1 es clonar la rama de T17 en una carpeta nueva. No reutilices ni sobrescribas la carpeta, el `.env`, el entorno virtual ni el volumen Docker de I1. La carpeta nueva genera además un proyecto Compose independiente; se reserva el puerto `5433` para su PostgreSQL.

En Terminal, sitúate en el directorio padre de la carpeta de la instalación I1 (por ejemplo, si I1 está en `~/47GIIN-I1`, ejecuta `cd ~`). Desde ese directorio ejecuta:

```sh
git clone --branch test/t17-integrated-verification https://github.com/agustinleoarriola/47GIIN-inventarios-academico.git 47GIIN-I2-demo
cd 47GIIN-I2-demo
cp .env.example .env
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

Edita únicamente el nuevo `.env` con un editor local. Conserva los nombres de variables que ya trae `.env.example`, y asigna una base, usuario y contraseña de desarrollo propios; establece `DB_PORT=5433`. Genera una clave Django local con `openssl rand -hex 32` y pega el resultado solo en este archivo. No compartas ni subas `.env`. Antes de iniciar servicios, confirma que la instalación antigua sigue intacta y que el puerto 5433 está libre. Luego, desde `47GIIN-I2-demo`:

```sh
export COMPOSE_PROJECT_NAME=47giin-i2-demo
docker compose config --quiet
docker compose up -d --wait db
set -a
. ./.env
set +a
python manage.py migrate --noinput
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py seed_i1_demo
python manage.py seed_i1_catalog
python manage.py seed_i2_initial_stock
python manage.py seed_i2_demo
python manage.py show_i2_demo_stock
python manage.py runserver 127.0.0.1:8000
```

`seed_i1_demo` puede mostrar las credenciales ficticias al crearlas; guárdalas fuera del repositorio. La consulta de saldos es de solo lectura. En otra terminal, abre `http://127.0.0.1:8000/accounts/login/`; el alta de preparación está en `http://127.0.0.1:8000/preparaciones/alta/`. Las cargas seed son idempotentes, pero `seed_i2_initial_stock` no repone saldos en una base ya utilizada. No ejecutes `docker compose down -v`: conserva la carpeta y el volumen nuevos si quieres mantener la base I2. La instalación I1 y su volumen no necesitan detenerse ni modificarse.

No se adjuntan capturas de navegador desde esta sesión. Se inició Django local y `/accounts/login/` respondió HTTP 200, pero el navegador remoto devolvió `Missing or invalid bearer token` al intentar llegar al servidor local; no comparte la red del entorno de pruebas. Para evidencias visuales, en el Mac inicia la demo con los comandos anteriores y usa `Cmd+Shift+5` (ventana o área) o `Cmd+Shift+4`. Captura: (1) login, sin credenciales visibles; (2) catálogo con las dos materias primas y equivalencias; (3) receta «Cóctel académico ficticio» con sus ingredientes; (4) formulario de preparación en `/preparaciones/alta/` como Bartender; (5) detalle resultante con consumos y referencias históricas; y (6) salida de `show_i2_demo_stock` en Terminal para evidenciar los saldos. Para denegaciones, captura el resultado del Bartender al intentar modificar catálogo/recetas y un intento anónimo redirigido al login. No muestres la terminal cuando `seed_i1_demo` imprima las contraseñas.

## Incidencias, límites y seguimiento

- PostgreSQL local fue 16.2 mediante pgserver. Docker no estaba disponible localmente; el resultado PG17.12 de la rama T17 proviene de Actions sobre Docker Compose, no de una ejecución Docker local.
- No se generaron horas efectivas: las 3 h de T17 en GitHub Projects siguen siendo estimación planificada.
- Una prueba automatizada de vistas con `TestClient` no sustituye una sesión exploratoria personal de UI en el Mac. La preparación de la receta ficticia ayuda a reproducir la demo.
- Las garantías contra SQL directo se limitan a triggers y restricciones disponibles; una cuenta administradora de PostgreSQL que desactive triggers o altere esquema queda fuera del modelo de amenaza.
- La evaluación de T17 no cierra los Product Backlog items globales ni acredita funciones no implementadas en I2.

## Trazabilidad

- [Planificación Sprint 2](SPRINT_2.md) · [Tablero Sprint 2](https://github.com/users/agustinleoarriola/projects/1/views/4)
- [Trazabilidad y calidad I2](TRAZABILIDAD_Y_CALIDAD_I2.md)
- [Modelo de datos del incremento I2](MODELO_DATOS_I2.md)
- [Pull requests](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pulls) · [Issue T17 #11](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/11)

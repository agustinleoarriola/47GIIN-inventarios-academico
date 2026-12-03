# Submodelo de datos inicial — acceso y catálogo de I1

**Fecha de elaboración:** 29/11/2026  
**Estado:** organización/membresía de acceso implementadas parcialmente (T6); submodelo de unidades y conversiones (T10), lectura inicial del catálogo (T9) y mantenimiento acotado del catálogo (T11) implementados parcialmente. El modelo completo y la verificación integral en 3FN siguen pendientes de revisión del estudiante.
**Issue:** [#4 — PB-005](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/4).

## Alcance

El submodelo permite identificar la organización académica objeto de estudio, asociar usuarios autenticados con un perfil, persistir materias primas ficticias y describir su unidad base y presentaciones comerciales. Atiende únicamente la consulta inicial de HU-I1-02 y el control de acceso de HU-I1-01.

No representa el modelo ER completo del producto. Permanecen fuera: proveedores, recetas y versiones, componentes de receta, movimientos, existencias, consumos, solicitudes de reposición, auditoría, reportes, ubicaciones y compras. El diseño integral y su verificación hasta 3FN siguen pendientes.

## Diagrama de entidades

~~~mermaid
erDiagram
    ORGANIZATION ||--o{ ORGANIZATION_MEMBERSHIP : includes
    AUTH_USER ||--o{ ORGANIZATION_MEMBERSHIP : assigned
    ORGANIZATION ||--o{ RAW_MATERIAL : catalogs
    UNIT ||--o{ RAW_MATERIAL : base_unit
    RAW_MATERIAL ||--o{ COMMERCIAL_PRESENTATION : offered_as
    UNIT ||--o{ COMMERCIAL_PRESENTATION : package_unit

    ORGANIZATION {
        bigint id PK
        string code UK
        string display_name
        boolean active
    }
    AUTH_USER {
        bigint id PK
        string username UK
        boolean is_active
    }
    ORGANIZATION_MEMBERSHIP {
        bigint id PK
        bigint organization_id FK
        bigint user_id FK
        string profile
        boolean active
    }
    UNIT {
        string code PK
        string name
        string dimension
        numeric factor_to_base
        boolean is_base
    }
    RAW_MATERIAL {
        bigint id PK
        bigint organization_id FK
        string code
        string name
        string base_unit_code FK
        boolean active
    }
    COMMERCIAL_PRESENTATION {
        bigint id PK
        bigint raw_material_id FK
        string name
        numeric package_quantity
        string package_unit_code FK
    }
~~~

`OrganizationMembership.profile` almacena el perfil efectivo dentro de la organización. La autorización no depende de grupos globales de Django. La unicidad `(organization_id, user_id)` limita a un perfil efectivo por organización.

## Entidades, claves y restricciones propuestas

| Entidad | Claves y atributos relevantes | Restricciones e intención |
|---|---|---|
| **Organization** | PK <code>id</code>; UK <code>code</code>; <code>display_name</code>, <code>active</code>. | <code>code</code> no vacío y único. Representa la organización ficticia; sin datos reales. |
| **Django User** | PK administrada por Django; nombre de usuario único; estado activo. | Reutiliza autenticación y credenciales gestionadas por Django; nunca se almacenan contraseñas en claro en entidades del proyecto. |
| **OrganizationMembership** | PK <code>id</code>; FK a Organization y User; <code>profile</code>, <code>active</code>. | Unicidad <code>(organization_id, user_id)</code>; perfil activo por organización; la autorización exige cuenta, organización y membresía activas. |
| **Unit** | PK <code>code</code>; <code>name</code>, <code>dimension</code>, <code>factor_to_base NUMERIC</code>, <code>is_base</code>. | Código único; factor positivo; unidad canónica con factor 1. Solo las unidades compatibles (misma dimensión/canónica) pueden convertirse. |
| **RawMaterial** | PK <code>id</code>; FK <code>organization_id</code>; <code>code</code>, <code>name</code>, FK <code>base_unit_code</code>, <code>active</code>. | Unicidad propuesta <code>(organization_id, code)</code>; nombre no vacío; unidad base obligatoria. Solo datos ficticios en I1. |
| **CommercialPresentation** | PK <code>id</code>; FK <code>raw_material_id</code>; <code>name</code>, <code>package_quantity NUMERIC</code>, FK <code>package_unit_code</code>. | <code>package_quantity &gt; 0</code>; nombre no vacío. La unidad base se obtiene de RawMaterial, no se copia aquí. La dimensión debe ser compatible con la unidad base. |

La política de precisión final (precisión y escala de cada columna <code>NUMERIC</code>) se concretará con el juego completo de unidades y migraciones. Esta decisión no debe reemplazar los requisitos de usar <code>Decimal</code> y <code>NUMERIC</code>.

## Relaciones y equivalencia exacta

- Una organización contiene cero o más materias primas y membresías.
- Un usuario puede tener una membresía en cada organización académica y recibe un perfil mediante `OrganizationMembership.profile`; en I1 habrá una organización ficticia de prueba.
- Cada materia prima referencia exactamente una unidad base y puede tener varias presentaciones.
- Cada presentación almacena la cantidad de la unidad comercial (por ejemplo, <code>0.7</code> L). La equivalencia a base se calcula, no se duplica en la fila:  
  <code>cantidad_base = package_quantity × factor_presentación / factor_unidad_base</code>.
- La conversión solo se acepta si ambas unidades pertenecen a la misma dimensión. La multiplicación y división usan <code>Decimal</code>; los factores se cargan como cadenas decimales exactas, nunca desde <code>float</code>.
- Con ml como base (factor 1) y L con factor 1000 respecto de ml, los ejemplos resultan <code>0.7 L = 700 ml</code> y <code>0.05 L = 50 ml</code>. Son ejemplos académicos, no referencias comerciales reales.

Las comprobaciones entre filas (misma dimensión, pertenencia activa y acceso a organización) corresponden a validación del servicio/ORM y deberán cubrirse al implementar. Las claves foráneas, unicidad y valores positivos deben expresarse también en la base de datos cuando proceda.

## Normalización: estado parcial

La separación de unidades evita repetir nombres y factores en cada producto; la presentación se relaciona con una materia prima y obtiene de esta la unidad base, evitando almacenar dos veces la unidad de destino y su equivalencia calculada. Los atributos de cada entidad dependen de su clave en este submodelo propuesto.

Esta revisión no equivale a una demostración formal de 3FN del producto completo. La identificación de claves candidatas, dependencias funcionales y normalización del ER de todos los módulos queda pendiente para PB-005.

## Trazabilidad y aceptación de T4

- PB-005, PB-002, PB-003 y PB-007; [issue #4](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/4).
- HU-I1-01: Organization, User y OrganizationMembership.profile soportan identidad y autorización inicial.
- HU-I1-02: RawMaterial, Unit y CommercialPresentation soportan lectura y equivalencias del catálogo.
- Criterios documentales de la issue cubiertos: entidades y restricciones mínimas identificadas; se declara expresamente pendiente el modelo ER completo y su 3FN.
- En la fecha de T4 el submodelo era documental. La implementación posterior de T6 y T10 se registra en sus documentos de resultados; el modelo ER integral y 3FN siguen pendientes.

## Fuentes consultadas

- Propuesta definitiva aprobada, módulos de acceso, catálogo y unidades, circuito operativo y entorno tecnológico, pp. 3–5 y 9.
- «Requisitos para el desarrollo práctico de la asignatura», modelo de datos completo y mínimo 3FN, p. 1.
- [Arquitectura inicial de I1](ARQUITECTURA_I1.md), [requisitos de I1](REQUISITOS_I1.md), [matriz de roles](MATRIZ_ROLES.md) y [Product Backlog aprobado](https://github.com/users/agustinleoarriola/projects/1/views/1).

PB-005 y el modelo de datos integral siguen abiertos; este submodelo no cierra el alcance completo.

## Extensión del submodelo — T12, recetas e ingredientes (02/12/2026)

Esta extensión implementa el alcance de diseño de T12 (PB-008, issue #15) sobre el esquema ya existente. Mantiene el catálogo y su unidad base como origen de las materias primas. No representa todavía el modelo integral del producto ni implementa el CRUD de T13, movimientos, existencias o consumos de T14–T16.

~~~mermaid
erDiagram
    ORGANIZATION ||--o{ RECIPE : owns
    RECIPE ||--o{ RECIPE_INGREDIENT : contains
    RAW_MATERIAL ||--o{ RECIPE_INGREDIENT : referenced_by
    UNIT ||--o{ RECIPE_INGREDIENT : measures

    RECIPE {
        bigint id PK
        bigint organization_id FK
        string code
        string name
        boolean is_active
    }
    RECIPE_INGREDIENT {
        bigint id PK
        bigint recipe_id FK
        bigint raw_material_id FK
        numeric quantity
        string unit_code FK
        boolean is_active
    }
~~~

`Recipe` usa la clave funcional `(organization_id, code)`, única en PostgreSQL. `RecipeIngredient` vincula receta, materia prima, cantidad y unidad; su clave candidata de negocio `(recipe_id, raw_material_id)` evita repetir la misma materia prima en una receta. La cantidad se almacena como `NUMERIC(24,6)` mediante `ExactDecimalField`: Decimal finito, positivo, con escala representable. `unit` debe compartir dimensión con `RawMaterial.base_unit` y la conversión al valor base debe ser exacta según `convert_quantity`.

Antes de guardar un ingrediente, el modelo vuelve a leer de PostgreSQL la receta, la materia prima y la unidad, y valida que receta y material pertenezcan a la misma organización y que la materia esté activa al crear o cambiar la asociación. Para una materia prima inactiva, compara el par persistido `(recipe_id, raw_material_id)` con el par propuesto: permite actualizar otros campos sin alterar la referencia histórica, pero rechaza crearla, reasignarla o trasladarla a otra receta. `Recipe.save()` y `RawMaterial.save()` impiden cambiar la organización después de crear el registro. Estas reglas entre filas se validan en la capa ORM: `QuerySet.update()`, `bulk_create` o SQL directo pueden omitirlas; la aplicación debe usar las rutas validadas. La unicidad y la cantidad positiva sí tienen restricciones relacionales; no se afirma que la base de datos imponga por sí sola todas las reglas de pertenencia o dimensión.

La clave foránea de ingrediente a materia prima usa `PROTECT`: una baja lógica (`RawMaterial.is_active=False`) conserva la fila y la referencia histórica; no se permite su borrado físico mientras una receta la use. La unicidad de materia prima por receta se aplica a componentes activos; así una composición puede retirar una línea y añadir posteriormente una nueva línea activa sin sustituir el registro histórico. T12 no define versiones de recetas, instrucciones de preparación, saldos ni movimientos.

La implementación está en `apps/recipes/models.py` y `apps/recipes/migrations/`; resultados y límites en [RESULTADOS_T12.md](RESULTADOS_T12.md). PB-008 integral, CRUD de recetas y normalización del modelo completo siguen pendientes.

## Historial de decisión de perfiles

La primera versión del submodelo mostraba `group_id` hacia `AUTH_GROUP`. T6, por aislamiento organizativo, implementó `OrganizationMembership.profile` como fuente de autorización. Este ER se actualiza para reflejar el diseño vigente: elimina la relación `AUTH_GROUP` y conserva un perfil por usuario y organización. Los grupos globales no conceden permisos de acceso de I1. La matriz de tres perfiles no cambia.


## Implementación parcial de T9 y límites del modelo

T9 incorpora `RawMaterial` y `CommercialPresentation` como entidades persistidas en PostgreSQL, relacionadas con `Organization` y `Unit`. Los códigos son únicos dentro de su ámbito, las cantidades comerciales deben ser positivas y `ExactDecimalField` comprueba que la escala sea representable antes de la escritura ORM. La compatibilidad de dimensiones se valida en la aplicación antes de guardar una presentación. No es una restricción `CHECK` relacional entre tablas; una escritura SQL directa podría omitirla. El catálogo no convierte este diagrama en el modelo integral del producto ni acredita por sí mismo la 3FN del sistema completo.

La cantidad y el factor se almacenan con campos decimales que PostgreSQL traduce a `NUMERIC(24,6)` y `NUMERIC(24,12)`, respectivamente. La validación previa evita que la escala de PostgreSQL redondee silenciosamente entradas del ORM. Ver resultados y límites en [RESULTADOS_T9.md](RESULTADOS_T9.md) y [RESULTADOS_T10.md](RESULTADOS_T10.md).


## Actualización de T11 — mantenimiento y baja lógica

T11 reutiliza las mismas entidades, sin migraciones ni cambios a la estructura de I1. `RawMaterial.is_active` y `CommercialPresentation.is_active` controlan las bajas lógicas; las claves foráneas y las presentaciones se conservan. Se mantiene la unicidad `(organization_id, code)` de materia prima y `(raw_material_id, code)` de presentación. La unidad base se fija al crear la materia y no puede modificarse por la pantalla de edición. La cantidad de presentación se valida como Decimal finito, positivo y exactamente representable con seis decimales antes de escribir; las magnitudes de la unidad comercial y base deben coincidir. La matriz de roles y los límites de validación están detallados en [MATRIZ_ROLES.md](MATRIZ_ROLES.md) y [RESULTADOS_T11.md](RESULTADOS_T11.md).

El detalle de inactivos queda consultable dentro de la organización para preservar el historial. El listado de trabajo solo muestra materias activas y presentaciones activas. Este comportamiento no modela todavía movimientos, recetas ni la dependencia futura de las referencias históricas, que se deberán diseñar antes de esos incrementos.


## T13 — capa de gestión de recetas (02/12/2026)

T13 reutiliza inicialmente las tablas `Recipe` y `RecipeIngredient` introducidas en T12. En la corrección de T15, `RecipeIngredient.is_active` permite retirar lógicamente un componente utilizado sin borrar su relación histórica; el detalle lo identifica como retirado y ya no ofrece acciones de edición/borrado. Las nuevas preparaciones filtran componentes activos. Esta ampliación conserva el criterio de T13 de retirar un ingrediente de la composición de trabajo y evita el error de FK protegida cuando hay consumos previos. La consulta y edición de recetas no escriben saldos ni movimientos.


## T14 — libro de movimientos y stock inicial (02/12/2026)

Este submodelo cubre T14 (PB-010/PB-026, issue #14), no el circuito de preparación/consumo de T15–T16 ni el modelo integral del producto. Cada evento vincula una organización, una materia prima de esa organización, una cantidad firmada exacta en su unidad base canónica, tipo, fecha, actor (o etiqueta de carga automatizada controlada) y referencia de origen.

~~~mermaid
erDiagram
    ORGANIZATION ||--o{ INVENTORY_MOVEMENT : records
    RAW_MATERIAL ||--o{ INVENTORY_MOVEMENT : affects
    UNIT ||--o{ INVENTORY_MOVEMENT : measures
    AUTH_USER o|--o{ INVENTORY_MOVEMENT : performs

    INVENTORY_MOVEMENT {
        bigint id PK
        bigint organization_id FK
        bigint raw_material_id FK
        numeric quantity_signed
        string unit_code FK
        string movement_type
        datetime occurred_at
        bigint actor_id FK nullable
        string actor_label
        string source_reference
    }
~~~

`INITIAL` y `IN` requieren cantidad positiva; `OUT` usa cantidad negativa; `ADJUSTMENT` permite ambos signos. Todos los movimientos prohíben cero. `source_reference` es único por organización para idempotencia y representa una línea/evento individual, no solo el identificador de una preparación que pueda generar varias filas. Para T15 se recomienda una referencia agrupable y distinta por movimiento, por ejemplo `prep:<preparation-id>:movement:<line-id>`; así se pueden localizar todas las líneas de una preparación sin colisionar con la restricción única. La unidad persistida debe ser exactamente `RawMaterial.base_unit` y ser canónica (`is_base=True`); la conversión/precisión se comprueba antes de persistir con Decimal y `convert_quantity`. Las claves foráneas `PROTECT` conservan la historia frente a bajas lógicas o borrados físicos de sus referencias.

El saldo no se copia en una tabla: se deriva como `SUM(quantity)` de los movimientos firmados por materia prima y organización. Antes de agregar, `stock_balance` compara todas las unidades históricas con la unidad base persistida y falla cerrado si encuentra una discrepancia; no devuelve un total dimensionalmente inválido. `RawMaterial.save()` impide cambiar la unidad base por la ruta normal del modelo. Esto mantiene una sola fuente de verdad; T14 no implementa descuentos de preparación, reglas de stock insuficiente ni el control de concurrencia del circuito de consumos. El comando `seed_i2_initial_stock` carga únicamente dos cantidades ficticias en `i1-demo`, con referencias estables únicas; repetirlo verifica los valores existentes y no duplica ni sobrescribe una referencia con contenido distinto.

La inmutabilidad queda protegida en las rutas ordinarias por `save`, `delete` y un `QuerySet` que rechaza actualización/eliminación masiva; PostgreSQL añade triggers que rechazan `UPDATE`, `DELETE` y `TRUNCATE`. Un administrador con privilegios para desactivar/eliminar triggers, alterar el esquema o restaurar datos puede evadir esas barreras. El `QuerySet.update()` de `RawMaterial` puede omitir el bloqueo de cambio de unidad base del `save()`; SQL directo también puede hacerlo. El saldo detecta movimientos históricos con unidad discordante y no los agrega, pero no repara los datos. Las reglas entre tablas (organización, unidad base y membresía/rol del actor) se validan en aplicación, no por una restricción relacional PostgreSQL: escrituras SQL directas de inserción pueden omitirlas. Las rutas válidas son el servicio `record_movement` (Responsable de barra con membresía activa) y el comando de gestión restringido para el stock inicial de demostración; no hay endpoint HTTP de movimientos en T14.

La consulta y edición de recetas no generan movimientos ni alteran este saldo. Los triggers no bloquean `INSERT`, por lo que permiten varias líneas de movimiento dentro de `transaction.atomic()`; un rollback revierte el conjunto, comprobado mediante `TransactionTestCase`. Como Django usa `TRUNCATE` para limpiar una prueba transaccional, el helper de test solo desactiva esos triggers durante el flush de una base `test_*` y los restaura en `finally`; durante el cuerpo de prueba y en producción permanecen activos. T16 bloquea las materias primas afectadas en orden de clave primaria antes de leer el saldo, y ejecuta el control y los movimientos en la misma transacción. Los errores de unicidad para idempotencia se manejan dentro de un savepoint para recuperar una solicitud simultánea sin dejar inutilizable la transacción. Las correcciones históricas deberán registrarse como movimientos compensatorios. La implementación, pruebas y límites se detallan en [RESULTADOS_T14.md](RESULTADOS_T14.md) y [RESULTADOS_T16.md](RESULTADOS_T16.md).

## T15 — preparación y snapshot de consumos (03/12/2026)

El submodelo T15 añade `Preparation` y `PreparationConsumption`. Una preparación pertenece a una organización y receta, registra cantidad entera producida, instante y usuario actor. Cada `PreparationConsumption` representa una línea aplicada y conserva cantidad/unidad definidas en la receta, cantidad decimal exacta consumida en unidad base, materia prima y una relación uno a uno al movimiento negativo. El UUID de la preparación agrupa la operación y la referencia de cada movimiento es individual (`prep:<preparation-id>:line:<consumption-id>:ingredient:<ingredient-id>`), por lo que los eventos no colisionan con la unicidad organizativa de T14. Las FK con `PROTECT` conservan la evidencia y evitan borrar materias primas, recetas o movimientos referenciados. Los ingredientes se retiran lógicamente, conservando el snapshot y sin intervenir en futuras preparaciones.

~~~mermaid
erDiagram
    ORGANIZATION ||--o{ PREPARATION : owns
    RECIPE ||--o{ PREPARATION : produces
    AUTH_USER ||--o{ PREPARATION : performs
    PREPARATION ||--|{ PREPARATION_CONSUMPTION : snapshots
    RECIPE_INGREDIENT ||--o{ PREPARATION_CONSUMPTION : source
    RAW_MATERIAL ||--o{ PREPARATION_CONSUMPTION : consumed
    INVENTORY_MOVEMENT ||--o| PREPARATION_CONSUMPTION : records
    ORGANIZATION ||--o{ PREPARATION_REQUEST : scopes
    AUTH_USER ||--o{ PREPARATION_REQUEST : submits
    PREPARATION_REQUEST |o--|| PREPARATION : resolves

    PREPARATION {
        uuid id PK
        bigint organization_id FK
        bigint recipe_id FK
        integer produced_quantity
        datetime occurred_at
        bigint actor_id FK
    }
    PREPARATION_CONSUMPTION {
        uuid id PK
        uuid preparation_id FK
        bigint ingredient_id FK
        bigint material_id FK
        numeric recipe_quantity
        string recipe_unit_id FK
        numeric consumed_quantity
        string base_unit_id FK
        bigint movement_id FK unique
    }
    PREPARATION_REQUEST {
        bigint id PK
        bigint organization_id FK
        bigint actor_id FK
        string idempotency_key
        string request_fingerprint
        uuid preparation_id FK unique nullable
        datetime created_at
    }
    RECIPE_INGREDIENT {
        bigint id PK
        bigint recipe_id FK
        bigint raw_material_id FK
        numeric quantity
        string unit_id FK
        boolean is_active
    }
~~~

`register_preparation` convierte cada cantidad de ingrediente mediante el servicio Decimal existente, multiplica por las unidades producidas, valida que el resultado cabe exactamente en `NUMERIC(24,6)` y, dentro de una única transacción, persiste preparación, movimiento por material y snapshot asociado. Una restricción única por `(preparation_id, ingredient_id)` impide registrar dos veces una línea dentro de la misma preparación. La preparación recibe UUID nuevo y contexto interno de registro solo durante la ejecución de `register_preparation`; su `save()` y `bulk_create()` rechazan la creación ordinaria externa. La escritura dedicada de movimientos requiere el mismo contexto activo y UUID: relee preparación e ingrediente desde PostgreSQL, comprueba organización, actor, perfil activo, receta, materia prima, unidad y cantidad, y enlaza movimiento/snapshot en esa misma transacción. Por ello, editar la receta después no permite agregar consumos a una preparación histórica; la referencia `prep:` por sí sola no autoriza una deducción. Las preparaciones y snapshots rechazan cambios/borrados mediante modelos y triggers PostgreSQL para `UPDATE`, `DELETE` y `TRUNCATE`. SQL directo de inserción puede crear filas incompletas porque los triggers no imponen todas las reglas entre tablas, pero no puede utilizar el servicio normal de consumo sin el contexto de registro activo; un administrador con privilegios puede alterar los triggers o el esquema. Una modificación posterior de la receta no reescribe el snapshot ni el movimiento inmutable. El servicio autoriza solo membresías activas de Bartender; `record_movement` sigue restringido a Responsable.

## T16 — idempotencia y consistencia de existencias (03/12/2026)

`PreparationRequest` conserva una clave idempotente por organización, actor y huella del contenido (receta y cantidad); la unicidad `(organization_id, idempotency_key)` serializa reintentos, y una clave reutilizada con datos distintos se rechaza. La solicitud y la preparación quedan confirmadas o revertidas juntas. Durante el registro se bloquea la receta y sus líneas, y después todas las materias primas afectadas en orden ascendente de ID; solo entonces se consultan los saldos derivados y se comparan con el consumo requerido. Una insuficiencia en cualquier ingrediente cancela toda la transacción. La garantía depende de PostgreSQL y del aislamiento usual READ COMMITTED; no se acredita para SQLite ni para lectores que ignoren el camino de escritura. Las operaciones ORM masivas y SQL directo pueden eludir validaciones de aplicación; la restricción única de clave y las restricciones del libro de movimientos siguen protegiendo sus invariantes de base de datos. El control de idempotencia no reemplaza los controles funcionales de autorización, tenant, exactitud Decimal o inmutabilidad.

Los triggers protegen escrituras ORM masivas y SQL directo de actualización, borrado y truncado. No cubren inserciones SQL directas ni cambios de esquema ejecutados por un administrador con privilegios para desactivar triggers; las relaciones entre organización, actor, líneas y movimientos se validan en el camino de aplicación. El helper transaccional solo desactiva esos triggers al limpiar una base aislada cuyo nombre empieza por `test_` y los restaura en `finally`; durante el cuerpo de prueba y en producción permanecen activos.

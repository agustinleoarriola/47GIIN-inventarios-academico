# Modelo de datos incremental de I3

**Estado:** descripción parcial del incremento; no representa el modelo completo del producto.  
**T18:** se reutilizan `Organization` y `OrganizationMembership` de I1. T18 no duplica entidades ni modifica las relaciones de catálogo, recetas, inventario o preparaciones integradas en I1/I2.

```mermaid
erDiagram
    ORGANIZATION ||--o{ ORGANIZATION_MEMBERSHIP : scope
    USER ||--o{ ORGANIZATION_MEMBERSHIP : member
    ORGANIZATION ||--o{ SUPPLIER : owns
    ORGANIZATION ||--o{ RAW_MATERIAL : owns
    ORGANIZATION ||--o{ RECIPE : owns
    ORGANIZATION ||--o{ PREPARATION : records
    ORGANIZATION ||--o{ INVENTORY_MOVEMENT : scopes
    ORGANIZATION ||--o{ REPLENISHMENT_REQUEST : scopes
    USER ||--o{ PREPARATION : bartender
    USER ||--o{ INVENTORY_MOVEMENT : records
    USER o|--o{ REPLENISHMENT_REQUEST : authors
    USER o|--o{ REPLENISHMENT_REQUEST : reviews
    USER o|--o{ REQUEST_EVENT : acts
    USER ||--o{ ALERT_REVIEW : reviews
    SUPPLIER o|--o{ COMMERCIAL_PRESENTATION : supplies
    RAW_MATERIAL ||--o{ COMMERCIAL_PRESENTATION : packaged_as
    RAW_MATERIAL }o--|| UNIT : base_unit
    RAW_MATERIAL o|--o| COMMERCIAL_PRESENTATION : replenishment_presentation
    RECIPE ||--|{ RECIPE_INGREDIENT : contains
    RAW_MATERIAL ||--o{ RECIPE_INGREDIENT : ingredient
    UNIT ||--o{ RECIPE_INGREDIENT : quantity_unit
    RECIPE ||--o{ PREPARATION : prepared_as
    PREPARATION ||--o{ PREPARATION_CONSUMPTION : snapshots
    RECIPE_INGREDIENT ||--o{ PREPARATION_CONSUMPTION : source
    RAW_MATERIAL ||--o{ PREPARATION_CONSUMPTION : consumed
    UNIT ||--o{ PREPARATION_CONSUMPTION : base_unit
    PREPARATION ||--o{ PREPARATION_REQUEST : idempotency
    INVENTORY_MOVEMENT ||--o| PREPARATION_CONSUMPTION : movement
    RAW_MATERIAL ||--o{ INVENTORY_MOVEMENT : ledger
    UNIT ||--o{ INVENTORY_MOVEMENT : quantity_unit
    RAW_MATERIAL ||--o{ REPLENISHMENT_REQUEST : requested_for
    COMMERCIAL_PRESENTATION ||--o{ REPLENISHMENT_REQUEST : snapshot_of
    UNIT ||--o{ REPLENISHMENT_REQUEST : base_unit
    REPLENISHMENT_REQUEST ||--|{ REQUEST_EVENT : history
    PREPARATION_CONSUMPTION o|--o{ REQUEST_EVENT : origin
    REPLENISHMENT_REQUEST ||--o{ REPLENISHMENT_ALERT : approved_basis
    PREPARATION_CONSUMPTION ||--o| REPLENISHMENT_ALERT : triggered_by
    REPLENISHMENT_ALERT ||--o| ALERT_REVIEW : reviewed
    REPLENISHMENT_REQUEST o|--o| ALERT_REVIEW : resulting_request
```

## Campos y relaciones reutilizados

- `Organization`: `id`, `code` (identificador técnico estable), `display_name` y `is_active`.
- `OrganizationMembership`: vínculo entre usuario y organización, perfil e indicador de actividad. La autorización de T18 requiere la membresía activa y la organización activa.
- Materias primas, recetas y movimientos mantienen sus claves foráneas actuales a `Organization`; la desactivación de una organización no elimina estas filas.
- El permiso de plataforma para crear organizaciones es metadato de autorización Django (`access.create_organization`), no una membresía ni una entidad nueva.

T18 permite editar el nombre visible, conserva el código como identificador estable para no romper la configuración y las relaciones de I1/I2, y desactiva lógicamente mediante `is_active=False`. La interfaz y el modelo rechazan borrado físico por las rutas ORM ordinarias. Operaciones ORM masivas distintas de `delete()` y SQL directo pueden omitir reglas de `save()`; se documentan como límite de la protección de aplicación.

La creación autorizada de una organización no inserta `OrganizationMembership`, no asigna perfiles y no concede acceso a su creador. La asignación de membresías requiere un flujo separado, fuera del alcance de T18.

## Proveedores (T19)

Cada proveedor tiene un identificador estable de base de datos, organización obligatoria, código, nombre y estado de actividad. La restricción de unicidad compuesta por organización y código reserva el código incluso después de la baja. Organizaciones distintas pueden reutilizarlo. La clave foránea protege a la organización frente a borrados en cascada. El borrado ordinario de una instancia o conjunto de proveedores está bloqueado. La desactivación conserva el identificador, nombre y código para la consulta histórica.

La migración añade una tabla vacía y conserva las presentaciones existentes. T20 deberá impedir asignar proveedores inactivos a nuevas presentaciones, comprobar que ambos registros pertenecen a la misma organización y conservar las referencias anteriores a una baja.

## T20 · Configuración de reposición

RawMaterial guarda mínimo y objetivo en unidad base como NUMERIC(24,6) y una FK protegida a CommercialPresentation. Una restricción CHECK exige tres valores nulos o una terna completa con mínimo ≥ 0 y objetivo > mínimo. La elección se limita a presentaciones activas de la propia materia y la equivalencia positiva se comprueba mediante convert_quantity, sin redondear.

La baja lógica de la materia o presentación suspende la configuración y conserva sus valores. La consulta revalida la equivalencia, por lo que también muestra suspendida una conversión histórica incompatible. El responsable puede reemplazar la presentación o retirar los tres valores en una materia activa.

CommercialPresentation.supplier es una FK opcional protegida. Una asignación nueva requiere proveedor activo de la misma organización. La baja del proveedor conserva la referencia y el detalle indica su estado. Las filas previas se migran sin configuración y sin proveedor. La configuración no escribe en el libro de movimientos ni en preparaciones.

## T21 · Solicitudes internas e historial

Una solicitud pertenece a una organización y a una materia prima. Conserva la unidad base, la presentación comercial y una instantánea del código y nombre de la presentación, cantidad por envase, unidad comercial y equivalencia en la unidad base. Por ejemplo, una jarra de 0,5 L conserva su equivalencia de 500 ml aunque luego se edite el catálogo. Las cantidades se expresan con ExactDecimalField y NUMERIC(24,6). La fecha de origen procede de la preparación que dio lugar al primer consumo asociado. La fecha de creación registra la escritura de la solicitud.

Cada versión de la solicitud tiene un evento. La creación parte de valores anteriores vacíos. Un cambio de cantidad registra ambas cantidades en unidad base y una revisión conserva la cantidad y registra ambos estados. Se guardan actor y fecha. Creación y cambio de cantidad enlazan a PreparationConsumption; su relación uno a uno identifica el InventoryMovement exacto. Los servicios validan organización, material, unidad y tipo del movimiento. El actor de la preparación permanece en Preparation. La solicitud y el evento distinguen autoría humana y de sistema. En T21 solo hay operaciones explícitas de un Responsable activo; la representación de sistema queda reservada para la generación futura. Una revisión exige usuario identificado.

La solicitud empieza Pendiente. Solo en ese estado se puede cambiar la cantidad o pasar a Aprobada o Rechazada. PostgreSQL aplica un índice único parcial sobre organización y materia para Pendientes y restricciones de cantidad, autoría y revisión. Una FK protegida impide perder las referencias. Los servicios bloquean la solicitud para actualizarla y escriben solicitud y evento en la misma transacción. Un disparador diferido comprueba antes del commit la presencia del evento de esa versión, sus valores anteriores y nuevos y la correspondencia con el consumo. Otro disparador impide alterar la instantánea, reabrir estados terminales o borrar filas. El historial rechaza UPDATE, DELETE y TRUNCATE. Las operaciones ordinarias de instancia y las escrituras masivas del ORM se canalizan por los servicios. La autorización del usuario de aplicación y la selección inicial de una presentación compatible se validan en esos servicios. El propietario del esquema puede modificar los disparadores; el modelo no constituye un registro externo a la base.

T21 añade tablas vacías y conserva la configuración y los datos de las iteraciones anteriores. La operación de registrar una preparación sigue siendo independiente de estas escrituras.

### Identidad del catálogo y autoría para T22

Desde replenishment.0003, PostgreSQL exige que la terna (materia, organización, unidad base) y la pareja (presentación, materia) de cada solicitud existan en el catálogo. Las claves foráneas compuestas validan también las filas existentes al migrar y protegen ambos extremos después. Los dos índices únicos de destino permiten a PostgreSQL referenciar esas combinaciones. La edición del nombre o tamaño de un envase sigue siendo posible porque sus valores históricos pertenecen a la instantánea de la solicitud. La selección de catálogo activo y la exactitud inicial de la copia de equivalencias corresponden al servicio. Las claves compuestas garantizan identidad, no autentican al escritor de SQL ni certifican el origen de cada valor copiado.

En T22, el servicio interno de generación deberá elegir SYSTEM por sí mismo al procesar un consumo confirmado, obtener la organización, materia y movimiento de registros persistidos, y crear o actualizar la solicitud con su evento dentro de la transacción autorizada. SYSTEM requiere actor de usuario nulo. El Bartender permanece identificado por el consumo. El cliente no debe poder seleccionar SYSTEM, suplantar al actor ni enviar un evento de sistema. Las revisiones siguen requiriendo un usuario Responsable activo. La ruta productiva de generación y su idempotencia quedan pendientes de T22.

## T22 · Reposición tras consumo confirmado

El registro idempotente devuelve la preparación existente en un replay. En una preparación nueva se bloquean la receta, sus ingredientes y todas las materias en orden ascendente de identificador. Tras persistir todos los consumos, se evalúa una vez cada materia y se consulta su saldo en la misma transacción. Solo se evalúa una configuración válida según T20 con saldo estrictamente inferior al mínimo. Las escrituras de movimientos por otras vías quedan fuera de este flujo.

La cantidad está expresada en unidad base. Al déficit hasta el objetivo se restan las cantidades aprobadas para esa organización y materia. Al no modelarse recepción ni conciliación en este incremento, todas las aprobaciones se consideran autorizaciones vigentes. Sobre un déficit positivo se aplica división Decimal con cociente y resto: se añade un envase si queda resto y se valida el resultado para NUMERIC(24,6). Un desbordamiento revierte la operación.

Una Pendiente conserva el múltiplo de su instantánea, incluso si cambia la configuración. Se registra un evento solo al cambiar la cantidad. Una nueva solicitud usa la presentación configurada y su equivalencia actual. Si existen aprobaciones y queda déficit después de descontarlas, se registra ReplenishmentAlert con referencia protegida a la aprobación más reciente y al consumo. Si ya existe una Pendiente, se recalcula por el mismo déficit residual y la alerta informa de esa necesidad al Responsable. La cantidad de la alerta expresa la necesidad residual redondeada en ese momento; acumular alertas como pedidos duplicaría la necesidad. Cada consumo puede originar como máximo una alerta. La revisión de esa información corresponde a T23.

La vía interna comprueba que la preparación coincide con el contexto activo de registro. El servicio asigna SYSTEM y usuario nulo al evento generado. El Bartender sigue identificado en la preparación y el movimiento. Las escrituras se confirman o revierten junto con el registro idempotente.

## T23 · Revisión interna

AlertReview registra una sola decisión por alerta, con Responsable, fecha y referencia opcional a una solicitud separada. El gestor histórico y el disparador PostgreSQL protegen la decisión frente a actualización y borrado. La revisión bloquea primero la materia, siguiendo el orden de T22. Una decisión explícita puede archivar la alerta o iniciar una Pendiente. En el segundo caso se comprueban configuración, saldo actual y todas las cantidades aprobadas. Se redondea únicamente la necesidad residual, se rechaza una cantidad superior a la mostrada en la alerta y se bloquea el alta si ya hay una Pendiente. La decisión y la eventual solicitud se confirman juntas. El reenvío de una revisión confirmada conserva el resultado anterior.

La consulta desde la organización incluye solicitudes, historial y alertas. Administración tiene lectura, Responsable puede revisar y Bartender carece de acceso. La actualización automática y sus eventos reutilizan T21/T22.


## Diagrama ER consolidado al cierre técnico de I3 (16/12/2026)

El diagrama reemplaza como referencia vigente al esquema parcial inicial; conserva el historial textual de cada tarea. Los campos específicos, restricciones PostgreSQL, instantáneas y límites de protección ORM continúan descritos en sus secciones T18–T23. `Unit` almacena dimensión y factor de conversión; no hay una entidad independiente de equivalencias. El actor es opcional donde la autoría de sistema es válida. El informe de stock y el indicador son consultas derivadas y no añaden entidades ni fuentes de saldo.

La relación de `PREPARATION_REQUEST` conserva la idempotencia de I2; `PREPARATION_CONSUMPTION` enlaza una vez al movimiento generado; eventos y alertas apuntan a consumos persistidos. Las referencias de presentación/proveedor y las bajas lógicas no eliminan la historia.

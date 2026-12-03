# Modelo de datos del incremento I2

**Actualizado:** 03/12/2026. **Estado:** diseño contrastado con T11–T16 integradas en `main`; pendiente de revisión final de I2 en T17. Este modelo cubre el incremento implementado, no el modelo completo del producto ni la normalización integral de todos los PB.

## Alcance

El incremento amplía el submodelo inicial de I1 con mantenimiento del catálogo, recetas versionables por edición de sus componentes, el libro histórico de movimientos, registro de preparaciones y controles transaccionales. Los datos usados para verificación/demo son ficticios. El alcance global aún incluye áreas que no se modelan aquí, como proveedores, abastecimiento, auditoría general, compras, ubicaciones y solicitudes de reposición.

## Catálogo y receta actual

```mermaid
erDiagram
    ORGANIZATION ||--o{ RAW_MATERIAL : owns
    RAW_MATERIAL ||--o{ COMMERCIAL_PRESENTATION : has
    ORGANIZATION ||--o{ RECIPE : owns
    RECIPE ||--o{ RECIPE_INGREDIENT : contains
    RAW_MATERIAL ||--o{ RECIPE_INGREDIENT : ingredient
    UNIT ||--o{ RECIPE_INGREDIENT : quantity_unit
```

`RawMaterial` pertenece a una organización y conserva su unidad base; una vez creado, no se puede cambiar la organización ni la unidad base mediante el guardado normal. `CommercialPresentation` conserva cantidad y unidad comercial. `Recipe` pertenece a una organización. `RecipeIngredient` relaciona receta y materia prima con cantidad, unidad y estado activo; solo puede haber una asociación activa por pareja receta/materia prima. La baja lógica de materia prima o ingrediente conserva referencias históricas, pero impide incorporar ese elemento a nuevas operaciones.

## Libro de inventario y preparación

```mermaid
erDiagram
    ORGANIZATION ||--o{ INVENTORY_MOVEMENT : scopes
    RAW_MATERIAL ||--o{ INVENTORY_MOVEMENT : affects
    ORGANIZATION ||--o{ PREPARATION : scopes
    RECIPE ||--o{ PREPARATION : prepared_from
    PREPARATION ||--o{ PREPARATION_CONSUMPTION : snapshots
    INVENTORY_MOVEMENT ||--o| PREPARATION_CONSUMPTION : records
```

`InventoryMovement` es el libro de cantidades firmado en unidad base, con tipo, fecha, actor y referencia individual. El saldo se deriva agregando movimientos; no se almacena como una segunda fuente de verdad. `Preparation` guarda organización, receta, cantidad producida, actor, fecha y solicitud idempotente. `PreparationConsumption` guarda snapshot por ingrediente/material con cantidad original de receta, unidad, cantidad consumida en unidad base y movimiento negativo relacionado. El snapshot mantiene el contexto de la operación aunque cambie la composición actual de la receta.

La tabla de solicitudes (`PreparationRequest`) tiene clave única por organización, huella de payload y relación a la preparación. Esto permite distinguir un reintento idéntico de la reutilización incorrecta de una clave. La integridad entre organización, materia prima, receta, actor, snapshot y movimiento se valida en el servicio transaccional y mediante restricciones/triggers descritos en el código y resultados.

## Claves, cantidades e integridad

- Las claves primarias son UUID para preparaciones y solicitudes, y claves Django en las demás entidades. Los códigos de materias primas y recetas son únicos por organización.
- Las cantidades persistidas usan `NUMERIC` con escala fija y validación previa a la escritura; la lógica usa `Decimal`, no `float`, y no redondea resultados intermedios.
- Las unidades se enlazan mediante claves foráneas a `Unit`; el servicio valida la magnitud y convierte a la unidad base antes del consumo.
- La unicidad activa de ingredientes evita duplicados en la composición actual, mientras que los snapshots se conservan de forma inmutable.
- La operación de preparación toma bloqueos de filas de materias primas en orden determinista, vuelve a calcular saldos tras adquirirlos y persiste solicitud, preparación, snapshots y movimientos dentro de una transacción.
- El saldo se deriva de movimientos inmutables. La repetición de una solicitud con el mismo payload devuelve su preparación; la misma clave con otro payload se rechaza.

## Garantías y límites

Los servicios, modelos, validaciones y triggers cubren las rutas ordinarias probadas. Las escrituras ORM masivas que omiten `save()` pueden saltar validaciones de modelo; los triggers protegen la inmutabilidad de filas históricas y las restricciones protegen invariantes expresables en SQL. SQL directo con privilegios para alterar esquema, desactivar triggers o cambiar datos de forma deliberada queda fuera del modelo de amenaza académico. No se afirma que todas las reglas multitabla se encuentren codificadas en constraints declarativas.

La prueba concurrente de T16 cubre solicitudes simultáneas sobre recetas distintas que comparten una materia prima y compiten por las últimas existencias mediante conexiones PostgreSQL independientes. La estrategia de orden de bloqueos reduce riesgos de deadlock, sin sustituir el tratamiento operativo de deadlocks en futuros procesos.

Este submodelo no acredita la normalización completa hasta 3FN del sistema global. Las relaciones de proveedores, compras, abastecimiento, inventario completo y demás PB quedan para iteraciones futuras.

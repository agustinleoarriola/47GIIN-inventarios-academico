# Modelo de datos incremental de I3

**Estado:** descripción parcial del incremento; no representa el modelo completo del producto.  
**T18:** se reutilizan `Organization` y `OrganizationMembership` de I1. T18 no duplica entidades ni modifica las relaciones de catálogo, recetas, inventario o preparaciones integradas en I1/I2.

```mermaid
erDiagram
    ORGANIZATION ||--o{ ORGANIZATION_MEMBERSHIP : authorizes
    USER ||--o{ ORGANIZATION_MEMBERSHIP : member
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

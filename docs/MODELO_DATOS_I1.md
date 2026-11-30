# Submodelo de datos inicial — acceso y catálogo de I1

**Fecha de elaboración:** 29/11/2026  
**Estado:** diseño documental parcial; organización y membresía implementadas parcialmente por T6. El catálogo, la equivalencia y el modelo completo/3FN siguen pendientes de implementación y revisión del estudiante.  
**Issue:** [#4 — PB-005](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/4).

## Alcance

El submodelo permite identificar la organización académica objeto de estudio, asociar usuarios autenticados con un perfil, persistir materias primas ficticias y describir su unidad base y presentaciones comerciales. Atiende únicamente la consulta inicial de HU-I1-02 y el control de acceso de HU-I1-01.

No representa el modelo ER completo del producto. Permanecen fuera: proveedores, recetas y versiones, componentes de receta, movimientos, existencias, consumos, solicitudes de reposición, auditoría, reportes, ubicaciones y compras. El diseño integral y su verificación hasta 3FN siguen pendientes.

## Diagrama de entidades

~~~mermaid
erDiagram
    ORGANIZATION ||--o{ ORGANIZATION_MEMBERSHIP : includes
    AUTH_USER ||--o{ ORGANIZATION_MEMBERSHIP : assigned
    AUTH_GROUP ||--o{ ORGANIZATION_MEMBERSHIP : grants
    ORGANIZATION ||--o{ RAW_MATERIAL : catalogs
    UNIT ||--o{ RAW_MATERIAL : base_unit
    RAW_MATERIAL ||--o{ COMMERCIAL_PRESENTATION : offered_as
    UNIT ||--o{ COMMERCIAL_PRESENTATION : package_unit
    UNIT ||--o{ UNIT : canonical_reference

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
    AUTH_GROUP {
        bigint id PK
        string name UK
    }
    ORGANIZATION_MEMBERSHIP {
        bigint id PK
        bigint organization_id FK
        bigint user_id FK
        bigint group_id FK
        boolean active
    }
    UNIT {
        string code PK
        string name
        string dimension
        string canonical_code FK
        numeric factor_to_canonical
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

<code>OrganizationMembership</code> aprovecha los grupos de Django para no duplicar la tabla de roles/permisos del framework. Para el primer incremento, cada usuario tendrá como máximo un perfil efectivo por organización; es una decisión de modelado simplificadora que el estudiante debe confirmar antes de implementarla.

## Entidades, claves y restricciones propuestas

| Entidad | Claves y atributos relevantes | Restricciones e intención |
|---|---|---|
| **Organization** | PK <code>id</code>; UK <code>code</code>; <code>display_name</code>, <code>active</code>. | <code>code</code> no vacío y único. Representa la organización ficticia; sin datos reales. |
| **Django User** | PK administrada por Django; nombre de usuario único; estado activo. | Reutiliza autenticación y credenciales gestionadas por Django; nunca se almacenan contraseñas en claro en entidades del proyecto. |
| **Django Group** | PK y nombre de grupo administrados por Django. | Se inicializarán los grupos académicos Bartender, Responsable de barra y Administración con cuentas de prueba. Los permisos se aplican en el servidor. |
| **OrganizationMembership** | PK <code>id</code>; FK a Organization, User y Group; <code>active</code>. | Unicidad propuesta <code>(organization_id, user_id)</code> para que el miembro tenga un perfil efectivo por organización. FK íntegra; cuenta y pertenencia activas requeridas al autorizar. |
| **Unit** | PK <code>code</code>; <code>name</code>, <code>dimension</code>, FK <code>canonical_code</code>, <code>factor_to_canonical NUMERIC</code>. | Código único; factor positivo; unidad canónica con factor 1. Solo las unidades compatibles (misma dimensión/canónica) pueden convertirse. |
| **RawMaterial** | PK <code>id</code>; FK <code>organization_id</code>; <code>code</code>, <code>name</code>, FK <code>base_unit_code</code>, <code>active</code>. | Unicidad propuesta <code>(organization_id, code)</code>; nombre no vacío; unidad base obligatoria. Solo datos ficticios en I1. |
| **CommercialPresentation** | PK <code>id</code>; FK <code>raw_material_id</code>; <code>name</code>, <code>package_quantity NUMERIC</code>, FK <code>package_unit_code</code>. | <code>package_quantity &gt; 0</code>; nombre no vacío. La unidad base se obtiene de RawMaterial, no se copia aquí. La dimensión debe ser compatible con la unidad base. |

La política de precisión final (precisión y escala de cada columna <code>NUMERIC</code>) se concretará con el juego completo de unidades y migraciones. Esta decisión no debe reemplazar los requisitos de usar <code>Decimal</code> y <code>NUMERIC</code>.

## Relaciones y equivalencia exacta

- Una organización contiene cero o más materias primas y membresías.
- Un usuario puede tener una membresía en cada organización académica y recibe un perfil mediante grupo; en I1 habrá una organización ficticia de prueba.
- Cada materia prima referencia exactamente una unidad base y puede tener varias presentaciones.
- Cada presentación almacena la cantidad de la unidad comercial (por ejemplo, <code>0.7</code> L). La equivalencia a base se calcula, no se duplica en la fila:  
  <code>cantidad_base = package_quantity × factor_presentación / factor_unidad_base</code>.
- La conversión solo se acepta si ambas unidades pertenecen a la misma dimensión. La multiplicación y división usan <code>Decimal</code>; los factores se cargan como cadenas decimales exactas, nunca desde <code>float</code>.
- Con factor de L = 1 y factor de ml = 0.001 respecto del litro canónico, los ejemplos resultan <code>0.7 L = 700 ml</code> y <code>0.05 L = 50 ml</code>. Son ejemplos académicos, no referencias comerciales reales.

Las comprobaciones entre filas (misma dimensión, pertenencia activa y acceso a organización) corresponden a validación del servicio/ORM y deberán cubrirse al implementar. Las claves foráneas, unicidad y valores positivos deben expresarse también en la base de datos cuando proceda.

## Normalización: estado parcial

La separación de unidades evita repetir nombres y factores en cada producto; la presentación se relaciona con una materia prima y obtiene de esta la unidad base, evitando almacenar dos veces la unidad de destino y su equivalencia calculada. Los atributos de cada entidad dependen de su clave en este submodelo propuesto.

Esta revisión no equivale a una demostración formal de 3FN del producto completo. La identificación de claves candidatas, dependencias funcionales y normalización del ER de todos los módulos queda pendiente para PB-005.

## Trazabilidad y aceptación de T4

- PB-005, PB-002, PB-003 y PB-007; [issue #4](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/4).
- HU-I1-01: Organization, User, Group y OrganizationMembership soportan identidad y autorización inicial.
- HU-I1-02: RawMaterial, Unit y CommercialPresentation soportan lectura y equivalencias del catálogo.
- Criterios documentales de la issue cubiertos: entidades y restricciones mínimas identificadas; se declara expresamente pendiente el modelo ER completo y su 3FN.
- Pendiente de revisión del estudiante; no hay SQL, migraciones, consultas, datos sembrados ni verificación ejecutada.

## Fuentes consultadas

- Propuesta definitiva aprobada, módulos de acceso, catálogo y unidades, circuito operativo y entorno tecnológico, pp. 3–5 y 9.
- «Requisitos para el desarrollo práctico de la asignatura», modelo de datos completo y mínimo 3FN, p. 1.
- [Arquitectura inicial de I1](ARQUITECTURA_I1.md), [requisitos de I1](REQUISITOS_I1.md), [matriz de roles](MATRIZ_ROLES.md) y [Product Backlog aprobado](https://github.com/users/agustinleoarriola/projects/1/views/1).

PB-005 y el modelo de datos integral siguen abiertos; este submodelo no cierra el alcance completo.

## Decisión de implementación de T6 (30/11/2026)

Para evitar que grupos globales de Django se conviertan en fuente ambigua de permisos entre organizaciones, la implementación guarda el perfil como una opción de `OrganizationMembership.profile`. La autorización consulta una membresía activa del usuario en la organización I1 y exige que la organización también esté activa. La unicidad `(organization_id, user_id)` conserva el supuesto de un perfil efectivo por organización descrito arriba.

Esta es una concreción de implementación que difiere del campo `group_id` dibujado en el primer submodelo: no se usan grupos globales para determinar el acceso de I1. La decisión no cambia los tres perfiles ni la matriz de permisos; queda sujeta a revisión del estudiante.

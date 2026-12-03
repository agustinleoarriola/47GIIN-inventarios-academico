# Arquitectura inicial — Django y PostgreSQL

**Fecha de elaboración:** 29/11/2026  
**Estado:** acceso y membresía parcial (T6), unidades/conversión decimal (T10) y consulta de catálogo de solo lectura (T9) implementados parcialmente; modelo integral pendiente.  
**Issue:** [#3 — PB-004](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/3).

> La evolución de los módulos de inventario y preparaciones de I2 está documentada en [MODELO_DATOS_I2.md](MODELO_DATOS_I2.md). Esta ampliación refleja T11–T16 y no reemplaza el alcance global aprobado.

## Decisión de arquitectura

Se propone una aplicación web modular en Python y Django, con PostgreSQL como motor relacional. La solución separa presentación, servicios/reglas de negocio y persistencia. Django gestiona autenticación y sesiones; cada vista protegida solicita autorización en el servidor antes de ejecutar la operación. La lógica de equivalencias queda en un servicio que usa `Decimal`; el ORM persiste y lee cantidades mediante campos decimales que se traducen a SQL `NUMERIC`.

Es una arquitectura inicial suficiente para HU-I1-01 y HU-I1-02. No pretende ser el diseño completo de los nueve módulos ni sustituir el modelo de datos integral que deberá alcanzar, como mínimo, tercera forma normal.

## Componentes y flujo

```mermaid
flowchart TB
    U["Usuario de prueba"]
    P["Presentación web<br/>vistas y plantillas Django"]
    A["Autenticación y autorización<br/>sesión + OrganizationMembership.profile activa"]
    S["Servicios de aplicación<br/>consulta de catálogo"]
    C["Servicio de equivalencias<br/>Decimal"]
    M["Modelos y ORM Django"]
    DB[("PostgreSQL<br/>NUMERIC")]
    TPV["TPV externo<br/>fuera de I1"]

    U --> P
    P --> A
    A --> S
    S --> M
    S --> C
    C --> M
    M --> DB
    TPV -. "integración futura, no implementada" .-> S
```

### Responsabilidades

| Componente | Responsabilidad en I1 | Dependencias |
|---|---|---|
| Presentación web | Recibir solicitudes, mostrar inicio de sesión y listado de productos ficticios con sus unidades. | Servicios de aplicación; no aplica políticas de acceso solo en la interfaz. |
| Autenticación/autorización Django | Validar credenciales, mantener sesión y comprobar permisos en cada petición protegida. | Usuario activo y membresía activa con perfil en la organización I1; los grupos globales no son fuente de autorización. |
| Servicios de aplicación | Coordinar consulta del catálogo y verificar las reglas antes de devolver los datos. | Autorización, ORM y servicio de equivalencias. |
| Servicio de equivalencias | Convertir magnitudes compatibles con aritmética decimal exacta; rechazar dimensiones incompatibles. | Unidades definidas en el modelo; usa `Decimal`, sin `float`. |
| Modelos y ORM | Representar organización y membresías con perfil por organización; añadir el submodelo parcial de unidades y cantidades decimales. | Configuración Django y PostgreSQL. |
| PostgreSQL | Persistir los datos ficticios y cantidades decimales con `NUMERIC`. | Esquema y migraciones, que se prepararán durante implementación. |

## Límites y dependencias

- Toda ruta protegida deberá atravesar el control de autenticación y autorización del servidor. El control se aplica también a solicitudes directas.
- Para I1 se consulta un catálogo pequeño de datos ficticios y equivalencias; no se implementan los CRUD completos de organización, productos, proveedores o recetas.
- La operación de registro de preparaciones, el descuento transaccional de existencias, la reposición automática y la auditoría integral pertenecen a funcionalidades posteriores del producto aprobado.
- La integración con TPV se representa únicamente como una extensión futura del canal de entrada. No se implementa ni se asume una interfaz externa concreta en I1.
- El servicio de equivalencias evita redondeos intermedios. La precisión/escala concreta de las columnas `NUMERIC` se definirá al preparar los modelos y migraciones, en función de las unidades y requisitos completos.

## Criterios de aceptación documental de T3

- Componentes de presentación, aplicación, conversión, autenticación y persistencia identificados con responsabilidades y dependencias.
- Se documenta la autorización en servidor y la persistencia PostgreSQL con `NUMERIC`.
- Se separan los límites de I1 de TPV y del circuito transaccional futuro.
- Estado: **T6, T9 y T10 implementan componentes iniciales y cuentan con pruebas; el tutor principal verificó independientemente T6 (8/8) y el conjunto T8/T10 (16/16) el 30/11/2026. T9 incluye solo consulta de lectura; CRUD y arquitectura integral siguen pendientes.**

## Trazabilidad y fuentes

- PB-004, HU-I1-01 y HU-I1-02; [issue #3](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/3).
- [Requisitos de I1](REQUISITOS_I1.md), [roles y permisos](MATRIZ_ROLES.md) y [submodelo inicial](MODELO_DATOS_I1.md).
- Propuesta definitiva aprobada, «Entorno tecnológico y metodológico», «Control de acceso e integridad» e «Interfaz de ventas e integración futura con TPV», pp. 4, 9.
- «Requisitos para el desarrollo práctico de la asignatura», diseño de arquitectura y persistencia, p. 1.
- [Aclaraciones docentes contrastadas](CRITERIOS_DOCENTES_2026-11-28.md).

PB-004 se aborda parcialmente: el diseño modular y los límites se concretan para estas historias; la arquitectura completa del producto sigue pendiente.

## Integración parcial T9

La vista de catálogo consulta `RawMaterial` y `CommercialPresentation` mediante el ORM y PostgreSQL. La capa de presentación renderiza las equivalencias calculadas por el servicio de unidades; la autorización del servidor recupera la membresía activa y limita el conjunto a su organización. La escritura de muestras se separa en el comando idempotente `seed_i1_catalog`. No se incorporan operaciones CRUD ni flujos de inventario de I2. La validación completa con Docker Compose y PostgreSQL 17.12 sigue pendiente.

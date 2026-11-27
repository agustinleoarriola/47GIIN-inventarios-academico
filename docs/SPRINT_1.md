# Iteración 1 — planificación de trabajo

**Estado:** planificada, no iniciada. **Duración prevista:** 1 al 14 de diciembre de 2026 (14 días, a confirmar frente al campus). **Capacidad propuesta:** 30 horas netas (15 h/semana, hipótesis). **Responsable:** estudiante en Single Scrum.

## Objetivo (Sprint Goal)
Disponer de una primera versión reproducible del sistema, basada en Django y PostgreSQL, capaz de autenticar usuarios ficticios y restringir una funcionalidad según el rol asignado.

## Historia de usuario principal
**HU-I1-01**, refinamiento de PB-020: «Como miembro autorizado del equipo, quiero iniciar sesión y acceder únicamente a las funciones de mi rol para proteger las operaciones del sistema».

**Criterios:** (1) login con credenciales correctas; (2) rechazo de incorrectas; (3) una vista interna solo visible para rol autorizado; (4) autorización aplicada en el servidor; (5) pruebas reproducibles y documentadas.

## Descomposición técnica

| Ref. | Origen | Trabajo técnico | Horas | Alcance respecto al PB |
|---|---|---|---:|---|
| T1 | PB-002 | Refinar requisitos de acceso y criterios I1 | 3 | Parcial |
| T2 | PB-003 | Definir actores, perfiles y permisos | 4 | Completo si se valida matriz de 3 roles |
| T3 | PB-004 | Delimitar arquitectura inicial Django/PostgreSQL | 4 | Parcial |
| T4 | PB-005 | Diseñar submodelo mínimo de acceso y organización | 4 | Parcial |
| T5 | PB-019 | Inicializar repositorio y entorno reproducible | 6 | Completo si se verifica |
| T6 | PB-020 | HU-I1-01: autenticación y autorización por rol | 6 | Completo si se verifica |
| T7 | PB-017 | Probar acceso y registrar resultados I1 | 3 | Parcial |
| **Total** | | | **30** | |

## Secuencia propuesta
- 1–2 dic: refinamiento y roles (T1, T2).
- 3–4 dic: arquitectura y submodelo (T3, T4).
- 5–7 dic: repositorio, entorno, configuración y migraciones (T5).
- 8–11 dic: login y autorización de acceso (T6).
- 12–14 dic: pruebas y evidencias, revisión del incremento (T7).

El calendario es orientativo: no sustituye el registro de tiempos reales.

## Definición de terminado del incremento
- Proyecto reproducible con instrucciones, variables de entorno de ejemplo sin secretos y migraciones ejecutables.
- Aplicación Django conectada a PostgreSQL, iniciable en un entorno limpio.
- Roles y matriz de permisos de tres perfiles documentados; al menos dos permisos contrastados en pruebas.
- Casos de credenciales válidas, inválidas y acceso denegado con resultados registrados.
- Commits y GitHub Issues enlazados a los elementos PB.

## Fuera de alcance de I1
CRUD completo de organización, materias primas, recetas, conversión decimal, consumo de stock y reposición. Los diseños globales PB-002, PB-004, PB-005 y PB-017 siguen abiertos después del avance parcial aquí previsto.

## Pendientes administrativos
La captura del campus mostraba **Planificación #1** y **Informe #1 + Planificación #2** con fecha 30/11/2026. Conforme al comunicado docente, primero se entrega la planificación, después se ejecuta el sprint y finalmente se informa del cierre. Se debe confirmar el vencimiento efectivo del informe; no se redactará como concluido un sprint aún no ejecutado.

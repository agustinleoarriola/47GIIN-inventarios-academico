# Corrección de etiquetas visibles antes de I3

**Origen:** observación del profesor recibida antes de iniciar la implementación funcional de I3.  
**Seguimiento:** actuación preparatoria vinculada a T27 — integración de navegación y circuito de abastecimiento (issue #34).  
**Estado:** corrección en revisión mediante la PR asociada; no cierra T27 ni modifica su estimación de 2 h.  
**Alcance:** presentación de textos y actualización de etiquetas en los datos de demostración existentes.

## Cambio aplicado

Se retiraron de los encabezados, enlaces y mensajes visibles de la aplicación las denominaciones «ficticio», «ficticia», «ficticios» y «ficticias». El catálogo y la lista de recetas se identifican ahora por su contenido. Los registros de demostración usan estos nombres:

| Registro identificado por código estable | Nombre mostrado |
|---|---|
| Organización `i1-demo` | Barra Central |
| Materia prima `muestra-concentrado` | Concentrado de cítricos |
| Presentación `presentacion-070` | Botella de 0,7 L |
| Materia prima `muestra-esencia` | Esencia de vainilla |
| Presentación `presentacion-005` | Frasco de 0,05 L |
| Materia prima existente `demo-jarabe`, si está presente | Jarabe de vainilla |
| Receta `demo-cocktail-i2` | Cóctel de la casa |

Los códigos estables siguen siendo identificadores internos y las cantidades, unidades, permisos y reglas de negocio no cambian.

## Actualización de instalaciones existentes

`seed_i1_demo`, `seed_i1_catalog` y `seed_i2_demo` actualizan en sitio los nombres de sus registros reconocidos. La operación conserva las claves primarias y foráneas, así como las presentaciones e ingredientes existentes. Los seeds verifican antes las propiedades funcionales que deben permanecer estables y se pueden ejecutar repetidamente. `seed_i1_catalog` también renombra el producto `demo-jarabe` solo si aún tiene la etiqueta técnica `demo-jarabe`; no crea ese producto si falta.

En una instalación local existente, después de actualizar el código y activar el entorno del proyecto, ejecutar en este orden:

```bash
python manage.py seed_i1_demo
python manage.py seed_i1_catalog
python manage.py seed_i2_demo
```

No hace falta volver a cargar el stock inicial para cambiar estas etiquetas.

El seed de inventario escribe para nuevas cargas una etiqueta neutra de actor. No modifica filas históricas de movimientos: el historial de inventario es inmutable y no se cambian actores, referencias, saldos ni cantidades. La etiqueta histórica de la carga automatizada no se muestra en las pantallas actuales de la aplicación.

## Verificación y límites

Se amplió la regresión del seeding para cubrir la migración de etiquetas antiguas, la conservación de identificadores y relaciones, la idempotencia y la ausencia de cambios en movimientos/saldos. La respuesta del catálogo y la pantalla protegida comprueban que las etiquetas retiradas no aparecen en la interfaz. La documentación técnica puede seguir indicando que los datos son sintéticos; esa aclaración no se presenta como texto de interfaz.

En GitHub Actions, la ejecución **Verificación I1 PostgreSQL**, run [48389688096](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48389688096), pasó sobre PostgreSQL 17.12: 115/115 pruebas en 6,984 s, `manage.py check` sin incidencias, comprobación de migraciones sin cambios y respuesta HTTP 200 del servidor. La primera ejecución detectó fallos en expectativas de pruebas y en fixtures visibles; se corrigieron en la misma rama y la ejecución indicada corresponde al commit de seguimiento. La comprobación Playwright del estado final de la rama, run [48390113501](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48390113501), también terminó correctamente y verificó los flujos de navegador de I1 con las nuevas etiquetas. El flujo se ajustó para ejecutarse en futuras modificaciones de `apps/**`.

No se ejecutaron pruebas localmente: el entorno de trabajo no dispone de Docker ni de `pgserver`. La validación completa de PostgreSQL se acredita con el run remoto indicado, no como una ejecución de esta sesión local.

Esta actuación no equivale a completar T27 ni a iniciar las funcionalidades de I3. No se editaron el Product Backlog, las fechas, las estimaciones, las capturas o los informes históricos de I1/I2.

## Ajuste tras revisión independiente de la PR #37

Se incorporó la etiqueta heredada exacta `Jarabe ficticio de prueba` al conjunto de nombres antiguos aceptados para `demo-jarabe`. La regresión comprueba además la etiqueta previa `demo-jarabe`, conserva la clave, organización, unidad base, estado, presentación y sus cantidades, y verifica que el movimiento y el saldo no cambian. Una etiqueta personalizada posterior queda intacta.

La nueva ejecución de **Verificación I1 PostgreSQL**, run [48397000163](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48397000163), pasó sobre PostgreSQL 17.12: 115/115 pruebas en 6,397 s, Django check sin incidencias, sin migraciones pendientes y respuesta HTTP 200. La comprobación de interfaz Playwright del mismo commit pasó en el run [48397000306](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48397000306).

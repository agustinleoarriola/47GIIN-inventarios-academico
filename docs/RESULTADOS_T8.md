# T8 (PB-007) — reglas de unidades para I1

**Fecha:** 30/11/2026.  
**Issue:** [#8 — modelar unidades y reglas exactas](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/8).  
**Estado:** documento de diseño generado; revisión del estudiante pendiente. La issue permanece abierta.

Se entregó [DISEÑO_UNIDADES_I1.md](DISEÑO_UNIDADES_I1.md), que define unidades base `ml`, `g` y `unidad`, incorpora `L` para los ejemplos, establece compatibilidad por magnitud y factores hacia unidad base, y especifica la persistencia de cantidades y factores decimales.

La equivalencia `0,7 L = 700 ml` y `0,05 L = 50 ml` queda documentada con su cálculo. PB-007 integral permanece abierto: no se definieron todas las unidades comerciales ni se creó el catálogo de materias primas, presentaciones o la pantalla T9. El código y las pruebas de ejecución se documentan por separado en T10.

| Criterio de issue #8 | Estado |
|---|---|
| Ejemplos de conversión documentados | Satisfecho en diseño |
| Persistencia y unidad almacenada especificadas | Satisfecho en diseño |
| Alcance completo de unidades comerciales sigue pendiente | Conservado como pendiente |



## Revisión independiente del tutor principal

El 30/11/2026 el tutor principal revisó la documentación de T8 y ejecutó independientemente las 16 pruebas existentes de acceso y conversión sobre PostgreSQL 16.2: 16/16 superadas, 20 migraciones en la base de pruebas, `manage.py check` sin incidencias, `makemigrations --check --dry-run` sin cambios y sin regresiones en las ocho pruebas de autenticación/autorización. Esta evidencia es una ejecución del tutor, no de ChatGPT Work. La inspección adicional de la escritura directa de cantidades reveló la necesidad de reforzar la validación previa a NUMERIC; la corrección y las pruebas posteriores se registran en [RESULTADOS_T10.md](RESULTADOS_T10.md).

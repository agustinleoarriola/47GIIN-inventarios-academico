# Guía reproducible de demostración I3

## Entorno

Usar Python 3.12.14 y PostgreSQL 17.12 con una base aislada. Seguir la configuración de [README](../README.md): instalar requirements, configurar una copia local de `.env`, iniciar PostgreSQL y aplicar `python manage.py migrate`. Ejecutar después `python manage.py check` y `python manage.py makemigrations --check --dry-run`.

## Datos sintéticos locales

En una base de demostración vacía, cargar las semillas idempotentes:

```sh
python manage.py seed_i1_demo
python manage.py seed_i1_catalog
python manage.py seed_i2_initial_stock
python manage.py seed_i2_demo
```

Las credenciales aleatorias se muestran solo al crearlas; no se deben guardar en documentación ni commits. Utilizar la navegación de la aplicación para iniciar sesión como uno de los perfiles de prueba y seleccionar la organización asignada. No copiar datos reales del negocio.

## Recorrido automatizado I3

La evidencia reproducible más completa es el workflow [evidence-t28.yml](../.github/workflows/evidence-t28.yml), ejecutado sobre PostgreSQL nuevo. El script de navegador crea su propio conjunto efímero y sintético y recorre la configuración, once preparaciones, descuento, solicitud, revisión, historial/alerta, informe de movimientos, stock bajo e indicador. Las capturas son artefactos originales del run; no son imágenes retocadas ni deben reemplazarse por capturas de otra sesión. Ver el índice y resultados en [RESULTADOS_T28.md](RESULTADOS_T28.md).

Las rutas directas se usan solo en las comprobaciones negativas de autorización. Bartender registra preparaciones; Responsable revisa; Administración consulta según matriz. La demostración no implica permisos adicionales ni crea compras, recepción, precios o facturación.

# T5 (PB-019) — configuración inicial del entorno

**Fecha del trabajo documental y de configuración:** 29/11/2026 (Europe/Madrid).  
**Issue:** [#5 — PB-019](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/5).  
**Estado:** scaffold y configuración inicial subidos. El arranque y las migraciones se verificaron de forma independiente en PostgreSQL 16.2 por el tutor principal el 30/11/2026; la ejecución con Docker Compose y PostgreSQL 17.12 sigue pendiente. La issue permanece abierta.

## Revisión de coherencia T1–T4

Antes de añadir el código se revisaron [requisitos](REQUISITOS_I1.md), [matriz de permisos](MATRIZ_ROLES.md), [arquitectura](ARQUITECTURA_I1.md), [submodelo](MODELO_DATOS_I1.md) y la planificación de I1.

- El proyecto fuerza el backend PostgreSQL desde variables de entorno; no contiene fallback SQLite.
- La configuración incluye solo componentes integrados de Django. No implementa login, perfiles, membresías, catálogo, unidades ni lógica de negocio; corresponden a T6 y posteriores.
- No se crean todavía modelos de negocio ni migraciones propias, para no transformar el diseño parcial T4 en un esquema implementado. La orden `migrate` aplicará únicamente migraciones estándar de Django.
- `.env.example` contiene valores explícitos de reemplazo, sin credenciales utilizables. `.env` está excluido por `.gitignore`.

## Versiones fijadas

| Componente | Versión/configuración |
|---|---|
| Python | 3.12.14, fijado en `.python-version` |
| Django | 5.2.19 (rama LTS) |
| asgiref | 3.13.0 |
| sqlparse | 0.6.1 |
| Psycopg 3 y extra binary | 3.3.9 |
| Imagen PostgreSQL | `postgres:17.12-bookworm` |

Las versiones Python y Django son compatibles según la documentación de Django; Django 5.2 admite PostgreSQL 14 o superior. Se seleccionó el tag oficial de PostgreSQL 17.12 para poder repetir la instalación sobre la misma versión de servidor. Las versiones Python de las dependencias están fijadas en `requirements.txt`; no se generó un lock con hashes de wheels en esta sesión.

## Instalación prevista en un equipo con Docker

1. Copiar `.env.example` a `.env`, reemplazar `DJANGO_SECRET_KEY` y `DB_PASSWORD` por valores exclusivos de desarrollo. Generar una clave con:

   ~~~sh
   python -c 'import secrets; print(secrets.token_urlsafe(50))'
   ~~~

2. Crear y activar un entorno virtual con Python 3.12.14 e instalar las versiones fijadas:

   ~~~sh
   python3.12 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ~~~

3. Iniciar PostgreSQL 17.12 en el contenedor local:

   ~~~sh
   docker compose up -d db
   ~~~

4. Exportar al proceso de Django las variables del archivo local (Bash/zsh), aplicar el esquema integrado de Django, ejecutar la comprobación de configuración e iniciar el servidor:

   ~~~sh
   set -a
   . ./.env
   set +a
   python manage.py migrate
   python manage.py check
   python manage.py runserver
   ~~~

La aplicación se configuró para conectarse solo a PostgreSQL. Si falta una variable obligatoria, el servidor falla de forma explícita. No se debe subir `.env`.

## Registro real de ejecución en este Work

| Acción/comando ejecutado | Resultado observado |
|---|---|
| `python3 --version` | `Python 3.12.14` |
| `python3 -m pip --version` | `pip 26.2.2`, Python 3.12 |
| Importación de `django`, `psycopg`, `psycopg2` | Los tres módulos no están instalados. |
| Búsqueda de `docker`, `podman`, `postgres`, `pg_ctl`, `initdb`, `psql` en PATH | No se encontró ninguno de esos ejecutables. |
| `python3 -m django --version`, `psql --version`, `pg_isready` | No se pudo obtener versión ni respuesta; sus ejecutables/módulos no están disponibles. |
| `python manage.py migrate` y `python manage.py runserver` | No ejecutados: el entorno carece de Django y de un servidor PostgreSQL accesible. |

No se reportan migraciones, inicio de aplicación, pruebas, comandos de ejecución funcional ni horas reales. No se intentó sustituir PostgreSQL por SQLite.

## Criterios de aceptación de la issue #5

| Criterio | Estado en esta sesión | Evidencia/pendiente |
|---|---|---|
| Aplicación inicia en entorno limpio | **Verificada independientemente** | El tutor principal informa un arranque correcto y `/admin/login/` respondió HTTP 200 en un entorno virtual limpio con pgserver 0.1.4/PostgreSQL 16.2. Falta validar el flujo Docker Compose previsto. |
| Migraciones ejecutadas realmente sobre PostgreSQL | **Verificadas independientemente, con alcance distinto al Compose** | El tutor principal informa 18 migraciones estándar aplicadas y 18 filas consultadas en `django_migrations` en PostgreSQL 16.2. La variante Compose con PostgreSQL 17.12 sigue pendiente. |
| Instalación documentada y sin secretos comprometidos | **Parcial** | README, `.env.example` y `.gitignore` documentan/restringen variables; revisión manual de los archivos de configuración. El escaneo automático de secretos continúa pendiente. |

## Fuentes técnicas consultadas

- Documentación de Django 5.2: matriz Python/Django y motor PostgreSQL (Python 3.12 y PostgreSQL 14+).
- Documentación de instalación de Psycopg 3.3: extra `binary` para desarrollo.
- PostgreSQL: política de versiones soportadas y etiqueta oficial Docker `17.12-bookworm`.

El estudiante debe ejecutar los pasos de instalación en un entorno con Docker, revisar los cambios y adjuntar las salidas reales de `docker compose ps`, `python manage.py migrate`, `python manage.py check` y `python manage.py runserver` antes de dar por satisfecho T5.


## Verificación independiente comunicada por el tutor principal (30/11/2026)

Esta ejecución no corresponde a la sesión de ChatGPT Work que preparó el scaffold. Se registra como verificación independiente realizada por el tutor principal, según los resultados proporcionados para documentar T5:

| Comprobación | Resultado comunicado |
|---|---|
| Python / Django / Psycopg | Python 3.12.14, Django 5.2.19 y Psycopg 3.3.9 |
| Servidor de base de datos | PostgreSQL 16.2 iniciado con pgserver 0.1.4 en un entorno virtual limpio |
| Migraciones estándar | 18 aplicadas correctamente |
| Consulta de control | 18 registros en `django_migrations` |
| `python manage.py check` | 0 incidencias |
| Servidor Django | Inicio correcto |
| `GET /admin/login/` | HTTP 200 |

La ejecución acredita migraciones reales sobre PostgreSQL y un arranque correcto en esa configuración. No valida la imagen/servicio PostgreSQL 17.12 de Docker Compose, que permanece pendiente. También permanece pendiente el escaneo automático de secretos. Esta sesión incorpora el informe al documento; no repite ni se atribuye dicha ejecución.

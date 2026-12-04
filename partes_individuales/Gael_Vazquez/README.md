# Aportación Individual — Gael Alberto Vázquez Velázquez

- **Rol:** Ingeniero Tecnológico de Despliegue
- **Dedicación registrada:** `87.2 horas-persona` (`20 %` del proyecto)
- **Detalle original:** [LEEME_Gael_Vazquez.txt](LEEME_Gael_Vazquez.txt)

## Resumen de responsabilidades y entregables

1. **Arquitectura de software y diseño de datos (`E03`)**
   - Especificación de arquitectura por capas, pipeline ETL y flujo de compuertas de decisión: [`Arquitectura y Flujo de Toma de Decisiones - RutaCarmen.pdf`](rutacarmen/docs/Arquitectura%20y%20Flujo%20de%20Toma%20de%20Decisiones%20-%20RutaCarmen.pdf)

2. **API REST y capa de servicios (FastAPI)**
   - Definición de endpoints REST, esquemas Pydantic, respuestas HTTP, compresión GZip, CORS y entrega de la interfaz compilada: [`main.py`](rutacarmen/backend/app/main.py)
   - Orquestación de carga de red, población, cifras ITER, inicialización de datos semilla, ejecución en segundo plano con `threading.Lock` y parser CSV de rutas: [`servicios.py`](rutacarmen/backend/app/servicios.py)
   - Dependencias base de Python: [`requirements.txt`](rutacarmen/backend/requirements.txt)

3. **Persistencia relacional y seguridad**
   - Esquema ORM con SQLAlchemy 2 (8 tablas para SQLite local o PostgreSQL): [`db.py`](rutacarmen/backend/app/db.py)
   - Hash de contraseñas con `PBKDF2-HMAC-SHA256` (`200,000` iteraciones), tokens JWT `HS256` y autorización por perfiles (`ciudadano`, `planeador`, `administrador`): [`seguridad.py`](rutacarmen/backend/app/seguridad.py)
   - Script SQL y políticas Row Level Security (RLS) para Supabase: [`migracion.sql`](rutacarmen/supabase/migracion.sql)

4. **Empaquetado, configuración y despliegue (`E10`)**
   - Variables de entorno y configuración centralizada: [`config.py`](rutacarmen/backend/app/config.py), [`.env.ejemplo`](rutacarmen/.env.ejemplo)
   - Contenedor multi-etapa (Node 20 + Python 3.12) y orquestación con Docker Compose: [`Dockerfile`](rutacarmen/Dockerfile), [`docker-compose.yml`](rutacarmen/docker-compose.yml), [`.dockerignore`](rutacarmen/.dockerignore)
   - Lanzadores directos para ejecución local: [`INICIAR_RUTACARMEN.bat`](rutacarmen/INICIAR_RUTACARMEN.bat), [`INICIAR_RUTACARMEN.command`](rutacarmen/INICIAR_RUTACARMEN.command)
   - *(Nota: `E11` Reporte de instalación y compatibilidad figura en el registro de tareas como pendiente de anexar al repositorio).*

## Inventario de archivos (`15` archivos + `LEEME`)

- `LEEME_Gael_Vazquez.txt`
- `rutacarmen/.dockerignore`
- `rutacarmen/.env.ejemplo`
- `rutacarmen/Dockerfile`
- `rutacarmen/INICIAR_RUTACARMEN.bat`
- `rutacarmen/INICIAR_RUTACARMEN.command`
- `rutacarmen/backend/app/__init__.py`
- `rutacarmen/backend/app/config.py`
- `rutacarmen/backend/app/db.py`
- `rutacarmen/backend/app/main.py`
- `rutacarmen/backend/app/seguridad.py`
- `rutacarmen/backend/app/servicios.py`
- `rutacarmen/backend/requirements.txt`
- `rutacarmen/docker-compose.yml`
- `rutacarmen/docs/Arquitectura y Flujo de Toma de Decisiones - RutaCarmen.pdf`
- `rutacarmen/supabase/migracion.sql`

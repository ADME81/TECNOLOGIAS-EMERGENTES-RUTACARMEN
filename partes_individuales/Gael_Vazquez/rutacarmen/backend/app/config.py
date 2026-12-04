"""Configuración por variables de entorno (ver .env.ejemplo)."""
# Este módulo se importa primero que todos los demás: define rutas a los archivos de datos,
# la base de datos, el secreto de los tokens y las cuentas iniciales.
import os  # leer variables de entorno
import secrets  # generar un secreto aleatorio si no se define JWT_SECRETO
from pathlib import Path  # manejo de rutas independiente del sistema operativo

# Carpeta raíz del proyecto (rutacarmen/). __file__ es backend/app/config.py,
# así que subimos dos niveles: app -> backend -> rutacarmen.
RAIZ = Path(__file__).resolve().parents[2]

# Lee el archivo .env de la raíz del proyecto, si existe (claves de API, base de datos...). Las variables que ya
# estén definidas en el sistema tienen prioridad.
_env = RAIZ / ".env"
if _env.is_file():
    # Recorre el archivo línea por línea con formato CLAVE=valor
    for _l in _env.read_text(encoding="utf-8").splitlines():
        _l = _l.strip()
        # Ignora líneas vacías, comentarios (#) y líneas sin "="
        if _l and not _l.startswith("#") and "=" in _l:
            _k, _v = _l.split("=", 1)  # separa solo en el primer "=" (el valor puede contener "=")
            # setdefault: solo la guarda si no existe ya en el sistema; quita comillas del valor
            os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))

# --- Rutas a los archivos de datos (se pueden cambiar con variables de entorno) ---
DATOS = Path(os.getenv("RUTACARMEN_DATOS", RAIZ / "datos"))  # carpeta datos/
GRAFO = DATOS / "grafo_carmen.json"  # red vial de la isla (nodos y tramos de OpenStreetMap)
PUNTOS_CSV = DATOS / "puntos_demanda.csv"  # los 24 puntos de demanda iniciales
ESCENARIOS_SEMILLA = DATOS / "escenarios_semilla.json"  # escenarios precalculados que se cargan al iniciar
POBLACION = DATOS / "poblacion_esquinas.json"   # INEGI por esquina (recomendador de IA)
ITER = DATOS / "iter_campeche_2020.csv"  # INEGI ITER 2020 normalizado: cifras por localidad (scripts/normalizar_iter.py)
CVEGEO_CIUDAD = "040030001"  # clave INEGI de Ciudad del Carmen: entidad 04, municipio 003, localidad 0001
FRONTEND_DIST = Path(os.getenv("RUTACARMEN_FRONTEND", RAIZ / "frontend" / "dist"))  # interfaz React ya compilada
PRESENTACION = Path(os.getenv("RUTACARMEN_PRESENTACION", RAIZ / "docs" / "presentacion" / "rutacarmen.html"))  # página de presentación (solo admin)

# SQLite para desarrollo local; en producción, la cadena de conexión de Supabase (PostgreSQL):
# postgresql+psycopg://postgres.<ref>:<clave>@aws-0-<region>.pooler.supabase.com:5432/postgres
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{RAIZ / 'rutacarmen.db'}")

# Secreto con el que se firman los tokens JWT. Si no se define, se genera uno al azar en cada arranque
# (eso cierra todas las sesiones cada vez que se reinicia el servidor).
JWT_SECRETO = os.getenv("JWT_SECRETO") or secrets.token_urlsafe(32)
JWT_HORAS = int(os.getenv("JWT_HORAS", "12"))  # duración de una sesión, en horas

# Cuentas iniciales (solo se crean si la tabla de usuarios está vacía)
ADMIN_CORREO = os.getenv("ADMIN_CORREO", "admin@rutacarmen.mx")
ADMIN_CLAVE = os.getenv("ADMIN_CLAVE", "Admin2026!")
PLANEADOR_CORREO = os.getenv("PLANEADOR_CORREO", "planeador@rutacarmen.mx")
PLANEADOR_CLAVE = os.getenv("PLANEADOR_CLAVE", "Planeador2026!")

# Dominios a los que el navegador les permite llamar a la API (CORS). Por defecto, el servidor de
# desarrollo de Vite (puerto 5173). Se pueden poner varios separados por coma.
ORIGENES_CORS = [o for o in os.getenv("ORIGENES_CORS", "http://localhost:5173").split(",") if o]

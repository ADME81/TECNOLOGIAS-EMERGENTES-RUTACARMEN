#!/bin/bash
# RutaCarmen · lanzador para macOS (equivalente a INICIAR_RUTACARMEN.bat de Windows).
# Doble clic en Finder: crea backend/.venv la primera vez, instala dependencias,
# abre http://localhost:8000 y deja el servidor corriendo en esta ventana.

cd "$(dirname "$0")/backend" || exit 1

# Busca Python 3.11 o superior
PY=""
for c in python3.13 python3.12 python3.11 python3; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
    PY="$c"; break
  fi
done
if [ -z "$PY" ]; then
  echo "No se encontró Python 3.11 o superior."
  echo "Instálalo desde https://www.python.org/downloads/macos/ y vuelve a abrir este archivo."
  read -r -p "Pulsa Enter para cerrar..."; exit 1
fi

# Entorno virtual (solo la primera vez)
if [ ! -x ".venv/bin/python" ]; then
  echo "Creando el entorno virtual en backend/.venv ..."
  "$PY" -m venv .venv || { echo "No se pudo crear el entorno virtual."; read -r -p "Pulsa Enter para cerrar..."; exit 1; }
fi

# Dependencias (solo si faltan)
if ! .venv/bin/python -c "import fastapi, uvicorn, sqlalchemy, scipy, networkx, jwt, reportlab, multipart" >/dev/null 2>&1; then
  echo "Instalando dependencias, solo la primera vez ..."
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements.txt || { echo "Falló la instalación de dependencias. Revisa el mensaje de arriba."; read -r -p "Pulsa Enter para cerrar..."; exit 1; }
fi

if [ ! -f "../frontend/dist/index.html" ]; then
  echo "AVISO: falta frontend/dist. La API funcionará, pero la interfaz no. Compílala con: cd frontend && npm install && npm run build"
fi

echo
echo "RutaCarmen en http://localhost:8000   (documentación de la API: http://localhost:8000/docs)"
echo "Cuentas: admin@rutacarmen.mx / Admin2026!   planeador@rutacarmen.mx / Planeador2026!"
echo "Para detenerlo cierra esta ventana o pulsa Ctrl+C."
echo
(sleep 4 && open "http://localhost:8000") &
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
echo
echo "El servidor se detuvo."
read -r -p "Pulsa Enter para cerrar..."

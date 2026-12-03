@echo off
setlocal
title RutaCarmen - servidor
cd /d "%~dp0backend"

where py >nul 2>nul
if errorlevel 1 (
  echo No se encontro el lanzador "py". Instala Python 3.12 desde python.org y marca "Add python.exe to PATH".
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Creando el entorno virtual en backend\.venv ...
  py -m venv ".venv"
  if errorlevel 1 ( echo No se pudo crear el entorno virtual. & pause & exit /b 1 )
)

".venv\Scripts\python.exe" -c "import fastapi, uvicorn, sqlalchemy, scipy, networkx, jwt, reportlab, multipart" >nul 2>nul
if errorlevel 1 (
  echo Instalando dependencias, solo la primera vez ...
  ".venv\Scripts\python.exe" -m pip install --upgrade pip
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 ( echo Fallo la instalacion de dependencias. Revisa el mensaje de arriba. & pause & exit /b 1 )
)

if not exist "..\frontend\dist\index.html" (
  echo AVISO: falta frontend\dist. La API funcionara, pero la interfaz no. Compilala con: cd frontend ^&^& npm install ^&^& npm run build
)

echo.
echo RutaCarmen en http://localhost:8000   (documentacion de la API: http://localhost:8000/docs)
echo Cuentas: admin@rutacarmen.mx / Admin2026!   planeador@rutacarmen.mx / Planeador2026!
echo Para detenerlo cierra esta ventana o pulsa Ctrl+C.
echo.
start "" cmd /c "timeout /t 4 /nobreak >nul & start "" http://localhost:8000"
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
echo.
echo El servidor se detuvo.
pause

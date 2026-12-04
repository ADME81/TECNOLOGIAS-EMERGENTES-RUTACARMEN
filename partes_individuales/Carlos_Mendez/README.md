# Aportación Individual — Carlos Rafael Méndez González

- **Rol:** Especialista Funcional y Configuración
- **Dedicación registrada:** `87.2 horas-persona` (`20 %` del proyecto)
- **Detalle original:** [LEEME_Carlos_Mendez.txt](LEEME_Carlos_Mendez.txt)

## Resumen de responsabilidades y entregables

1. **Interfaz web en React + Vite (`E06`)**
   - Aplicación principal con navegación por perfiles (`Explorar`, `Simular`, `Comparar`, `Fallas`, `IA`, `Administrar`), controles de simulación, opiniones y gestión administrativa: [`App.jsx`](rutacarmen/frontend/src/App.jsx)
   - Cliente REST `fetch`, gestión de sesión JWT en `localStorage`, subida `FormData` y descargas binarias: [`api.js`](rutacarmen/frontend/src/api.js)
   - Estilos, estructura HTML, configuración Vite y compilación para producción: [`estilos.css`](rutacarmen/frontend/src/estilos.css), [`main.jsx`](rutacarmen/frontend/src/main.jsx), [`index.html`](rutacarmen/frontend/index.html), [`vite.config.js`](rutacarmen/frontend/vite.config.js), [`package.json`](rutacarmen/frontend/package.json), [`package-lock.json`](rutacarmen/frontend/package-lock.json), `rutacarmen/frontend/dist/`

2. **Cartografía interactiva y animación en Leaflet**
   - Componente cartográfico con renderizador `L.canvas` y 7 capas separadas (`base`, `rutas`, `red`, `fallas`, `puntos`, `marca`, `ia`) para animar la evolución y poda de más de 1,600 tramos: [`Mapa.jsx`](rutacarmen/frontend/src/Mapa.jsx)

3. **Asistente explicativo de IA (backend + interfaz)**
   - Módulo conversacional que envía únicamente indicadores agregados (nunca datos personales) a **NVIDIA** (`NVIDIA_API_KEY`), **Google Gemini** (`GEMINI_API_KEY`) o **Anthropic Claude** (`ANTHROPIC_API_KEY`), con respaldo automático local por reglas (`explicar_local`): [`asistente.py`](rutacarmen/backend/app/asistente.py)
   - Integración de la pestaña **IA** en interfaz (sugerencias del recomendador en el mapa y chat de preguntas).
   - *(Nota: el enlace del mockup en Figma `E04` y el documento `E12` Matriz de usuarios y perfiles figuran en el registro de tareas como pendientes de anexar al repositorio).*

## Inventario de archivos (`15` archivos + `LEEME`)

- `LEEME_Carlos_Mendez.txt`
- `rutacarmen/backend/app/asistente.py`
- `rutacarmen/frontend/dist/assets/index-CwUEkFWf.js`
- `rutacarmen/frontend/dist/assets/index-LObIda2n.css`
- `rutacarmen/frontend/dist/favicon.svg`
- `rutacarmen/frontend/dist/index.html`
- `rutacarmen/frontend/index.html`
- `rutacarmen/frontend/package-lock.json`
- `rutacarmen/frontend/package.json`
- `rutacarmen/frontend/public/favicon.svg`
- `rutacarmen/frontend/src/App.jsx`
- `rutacarmen/frontend/src/Mapa.jsx`
- `rutacarmen/frontend/src/api.js`
- `rutacarmen/frontend/src/estilos.css`
- `rutacarmen/frontend/src/main.jsx`
- `rutacarmen/frontend/vite.config.js`

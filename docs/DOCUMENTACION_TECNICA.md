# Documentación Técnica y de Responsabilidades — RutaCarmen (v1.6)

Sistema web de apoyo a la planeación de la red de camión urbano en Ciudad del Carmen, Campeche, basado en el modelo bioinspirado de adaptación de redes del moho *Physarum polycephalum* (Tero et al., 2010), análisis geográfico con OpenStreetMap, datos demográficos del Censo 2020 (INEGI) e inteligencia artificial.

---

## 1. Ficha académica

| Campo | Valor |
| --- | --- |
| **Institución** | Universidad Autónoma del Carmen |
| **Programa educativo** | Ingeniería de Software |
| **Asignatura** | Tecnología Emergente |
| **Docente** | Dra. Elvia Elvira Morales Turrubiates |
| **Versión documentada** | 1.6 (API declarada en `main.py`: `1.1.0`; frontend `package.json`: `1.0.0`) |

---

## 2. Equipo y quién hizo cada cosa

La distribución de responsabilidades por integrante (conforme al Plan de Proyecto v1.2 y al [Manual Técnico](Manual_Tecnico_RutaCarmen_v1.6.docx)) se detalla a continuación por subsistema y archivos del repositorio:

| Integrante | Rol | Responsabilidades y módulos cubiertos |
| --- | --- | --- |
| **Alan Daniel Matuzz Enriquez** | Líder de implantación y gestión (Product Owner) | Definición del problema, alcance, historias de usuario (`HU01`–`HU13`), gestión de riesgos, cronograma de entregas, coordinación del equipo y guion de presentación/pitch. |
| **Gael Alberto Vazquez Velazquez** | Ingeniero tecnológico de despliegue | API REST con FastAPI ([`backend/app/main.py`](../backend/app/main.py)), orquestación ([`servicios.py`](../backend/app/servicios.py)), configuración ([`config.py`](../backend/app/config.py)), esquema ORM ([`db.py`](../backend/app/db.py)), autenticación JWT y control por perfiles ([`seguridad.py`](../backend/app/seguridad.py)), integración con Supabase/PostgreSQL ([`supabase/migracion.sql`](../supabase/migracion.sql)), contenedorización ([`Dockerfile`](../Dockerfile), [`docker-compose.yml`](../docker-compose.yml)) y lanzadores locales (`INICIAR_RUTACARMEN.bat` / `.command`). |
| **Carlos Rafael Mendez González** | Especialista funcional y configuración | Interfaz web en React 18 + Vite ([`frontend/src/App.jsx`](../frontend/src/App.jsx), [`api.js`](../frontend/src/api.js), [`estilos.css`](../frontend/src/estilos.css), [`main.jsx`](../frontend/src/main.jsx)), mapa interactivo en Leaflet con renderizado en canvas y animación de iteraciones ([`frontend/src/Mapa.jsx`](../frontend/src/Mapa.jsx)), vistas *Explorar*, *Simular*, *Comparar*, *Fallas*, *IA* y *Administrar*, además de la experiencia diferenciada por perfil. |
| **Alison Veronica Cabral Rodríguez** | Analista de operación y conversión | Núcleo matemático y geográfico: grafo vial NumPy ([`backend/app/motor/red.py`](../backend/app/motor/red.py)), motor *Physarum* ([`physarum.py`](../backend/app/motor/physarum.py)), indicadores y referencias ([`indicadores.py`](../backend/app/motor/indicadores.py)), simulación de zonas inundadas y aristas críticas ([`fallas.py`](../backend/app/motor/fallas.py)), recomendador k-means ([`recomendador.py`](../backend/app/motor/recomendador.py)), notebook de prueba de concepto ([`notebooks/prueba_de_concepto_physarum.ipynb`](../notebooks/prueba_de_concepto_physarum.ipynb)) y scripts ETL de OpenStreetMap, INEGI y migración ([`scripts/`](../scripts)). |
| **Gabriel Ernesto González Palomo** | Scrum Master y calidad | Seguimiento ágil, suite de pruebas automatizadas ([`backend/tests/test_motor.py`](../backend/tests/test_motor.py), [`test_ia.py`](../backend/tests/test_ia.py), [`test_api.py`](../backend/tests/test_api.py)), pipeline de integración continua ([`.github/workflows/pruebas.yml`](../.github/workflows/pruebas.yml)), documentación del repositorio ([`README.md`](../README.md)), manual de usuario ([`docs/manual_de_usuario.md`](manual_de_usuario.md)), manual técnico y validación de calidad. |

> **Nota de trazabilidad:** El repositorio se preparó a partir de la entrega `RutaCarmen_v1.6` sin historial previo de commits (`.git`), por lo que la asignación anterior refleja los roles documentados en el Plan v1.2 y el Manual Técnico del proyecto. Funciones transversales como el asistente explicativo ([`backend/app/asistente.py`](../backend/app/asistente.py)) y el generador de reportes PDF ([`backend/app/reporte.py`](../backend/app/reporte.py)) se integran sobre la capa de API/servicios y el motor de indicadores.

---

## 3. Qué problema resuelve y alcance

En Ciudad del Carmen existen rutas urbanas con superposición de trazos, cobertura desigual entre colonias y vulnerabilidad ante cierres viales por lluvias e inundaciones. **RutaCarmen** permite simular propuestas de red sobre la traza vial real de la isla, medir su desempeño y someterlas a fallas o consulta ciudadana.

### Alcance y límites explícitos
- **Incluye:** mapa vial real (OpenStreetMap), simulación *Physarum* (modo camión urbano y modo personalizado), animación paso a paso, indicadores cuantitativos, comparación contra árbol mínimo y rutas actuales importadas por CSV, simulación de inundaciones, cálculo de distancia desde cualquier domicilio, recomendador de nuevas paradas con IA (k-means ponderado), asistente explicativo, opiniones ciudadanas, reportes en PDF y administración de puntos/usuarios.
- **No incluye:** seguimiento GPS en tiempo real, programación de horarios o frecuencias, cálculo de tarifas ni estudios de ingeniería civil, ambientales o financieros. Es una herramienta de apoyo a la planeación.

---

## 4. Arquitectura del sistema (SS1–SS9)

La aplicación sigue una arquitectura cliente-servidor por capas:

```mermaid
flowchart LR
  U[Visitante · Ciudadano · Planeador · Administrador] --> SS5[SS5 Interfaz React + Leaflet]
  SS5 -- HTTPS / JSON / JWT --> SS7[SS7 API REST FastAPI + Servicios]
  SS7 --> SS2[SS2 Motor Physarum]
  SS7 --> SS3[SS3 Evaluación e Indicadores]
  SS7 --> SS4[SS4 Fallas y Resiliencia]
  SS7 --> IA[IA: Recomendador k-means + Asistente]
  SS7 --> PDF[Reportes PDF Matplotlib + ReportLab]
  SS2 --> SS1[SS1 Grafo Vial NumPy]
  SS3 --> SS1
  SS4 --> SS1
  IA --> SS1
  SS7 --> SS6[(SS6 SQLite local o PostgreSQL / Supabase)]
  OSM[OpenStreetMap · INEGI 2020] -. scripts ETL .-> SS1
```

| Subsistema | Ubicación | Función |
| --- | --- | --- |
| **SS1** | `backend/app/motor/red.py` | Carga el grafo vial (`grafo_carmen.json`) en arreglos NumPy y resuelve búsquedas espaciales con `cKDTree`. |
| **SS2** | `backend/app/motor/physarum.py` | Implementa el modelo bioinspirado de Tero et al. (2010), sistema de Kirchhoff, evolución por Euler, poda y reparación. |
| **SS3** | `backend/app/motor/indicadores.py` | Calcula longitud total, distancia media (Dijkstra), tolerancia a fallas, cobertura a 500 m, árbol mínimo de Steiner y ajuste de rutas actuales. |
| **SS4** | `backend/app/motor/fallas.py` | Identifica tramos afectados por una zona circular inundada, detecta aristas puente (`nx.bridges`) y recalcula conectividad. |
| **SS5** | `frontend/src/` | Aplicación SPA en React 18 + Leaflet con 6 vistas y control de visibilidad por perfil. |
| **SS6** | `backend/app/db.py`, `seguridad.py`, `supabase/` | Modelo ORM de 8 tablas (SQLite / PostgreSQL), hash PBKDF2-SHA256, JWT HS256 y políticas RLS en Supabase. |
| **SS7** | `backend/app/main.py`, `servicios.py`, `config.py` | Endpoints REST, validación Pydantic, simulaciones en segundo plano con candado (`threading.Lock`) y carga de datos semilla. |
| **SS8** | `Dockerfile`, `docker-compose.yml`, `INICIAR_RUTACARMEN.*` | Empaquetado multi-etapa (Node 20 + Python 3.12) y scripts de arranque local. |
| **SS9** | `backend/tests/`, `notebooks/`, `docs/`, `.github/` | Pruebas unitarias y de integración, PoC en Jupyter, manuales e integración continua. |

---

## 5. Explicación detallada de cada módulo

### 5.1 Motor bioinspirado, evaluación e IA (`backend/app/motor/`)

1. **[`red.py`](../backend/app/motor/red.py) (`RedVial`)**
   - Almacena nodos (`lat`, `lon`, coordenadas proyectadas `xy` en metros) y aristas (`u`, `v`, longitud `L`, tipo de vía y nombre de calle) en arreglos NumPy.
   - Valida que los identificadores de nodos sean consecutivos de `0` a `n - 1`.
   - Expone búsqueda rápida del nodo más cercano (`cKDTree`) y muestreo de aristas cada 50 m para cálculos de cobertura y distancia a domicilio.

2. **[`physarum.py`](../backend/app/motor/physarum.py) (`Parametros`, `simular`)**
   - Modela cada calle como un tubo de longitud $L_{ij}$ y conductividad $D_{ij}$.
   - En cada iteración resuelve el sistema de Kirchhoff mediante la matriz laplaciana dispersa:
     $$\sum_j \frac{D_{ij}}{L_{ij}}(p_i - p_j) = b_i$$
   - Calcula el flujo $Q_{ij} = \frac{D_{ij}}{L_{ij}}(p_i - p_j)$ y actualiza la conductividad con Euler:
     $$D_{ij} \leftarrow D_{ij} + dt \cdot \left(\frac{|Q_{ij}|^\mu}{1 + |Q_{ij}|^\mu} - D_{ij}\right)$$
   - **Estrategias:**
     - `"promedio"` *(predeterminada)*: resuelve todas las fuentes en una sola factorización LU dispersa (`scipy.sparse.linalg.splu`) por iteración y promedia ponderando por los pesos de demanda.
     - `"aleatoria"`: selecciona una fuente al azar por iteración y resuelve con gradiente conjugado (`cg`) con precondicionador de Jacobi (respaldo LU).
   - **Parámetros validados:** `mu` $[0.5, 4.0]$, `I0` $[0.05, 50]$, `iteraciones` $[10, 3000]$, `dt` $[0.01, 1.0]$, `umbral` $(0, 1)$.
   - En modo `"camiones"`, usa $\mu = 1.5$ e $I_0 = 3.0$ para mantener caminos de respaldo (tolerancia a fallas `0.875`).
   - Al finalizar, poda las aristas por debajo del umbral relativo a $\max(D)$, elimina ramas muertas sin puntos de demanda y repara desconexiones si la poda aisló algún punto.

3. **[`indicadores.py`](../backend/app/motor/indicadores.py)**
   - **Longitud total (`longitud_km`)**: suma de longitudes de tramos en km.
   - **Distancia media (`distancia_media_km`)**: promedio de caminos más cortos (Dijkstra) entre todos los pares de puntos de demanda.
   - **Tolerancia a fallas (`tolerancia_fallas`)**: fracción de aristas cuya eliminación no desconecta la red.
   - **Cobertura (`cobertura_pct`)**: porcentaje de intersecciones viales situadas a $\le 500\text{ m}$ de la red propuesta.
   - **Referencias:** árbol de Steiner aproximado (red mínima de referencia) y red vial completa (`192.8 km`), además de razón costo/eficiencia relativa.

4. **[`fallas.py`](../backend/app/motor/fallas.py)**
   - `aristas_en_radio`: proyecta cada tramo sobre el segmento $(p, q)$ para detectar cuáles intersecan el círculo de radio `radio_m` alrededor de `(lat, lon)`.
   - `aristas_criticas`: obtiene las aristas puente con `nx.bridges` (puntos únicos de falla).
   - `simular_falla`: recalcula distancia media, cobertura útil y puntos desconectados tras cerrar los tramos seleccionados.

5. **[`recomendador.py`](../backend/app/motor/recomendador.py)**
   - Encuentra las esquinas sin cobertura ($> 500\text{ m}$ de la red).
   - Aplica **k-means++ ponderado con algoritmo de Lloyd** usando la población por esquina del Censo 2020 ([`datos/poblacion_esquinas.json`](../datos/poblacion_esquinas.json)).
   - Mueve cada centroide a la intersección real más cercana y estima cuántas personas quedarían cubiertas en un radio de `500 m`. Funciona completamente local con NumPy y SciPy.

---

### 5.2 Backend, base de datos, seguridad, asistente y PDF (`backend/app/`)

- **[`config.py`](../backend/app/config.py):** lee `.env` (sin sobrescribir variables del sistema), define rutas a `datos/`, `frontend/dist`, `DATABASE_URL` (SQLite por defecto en `rutacarmen.db`), `JWT_SECRETO`, `JWT_HORAS` (12 h por defecto), cuentas semilla (`ADMIN_CORREO`, `PLANEADOR_CORREO`) y `ORIGENES_CORS`.
- **[`db.py`](../backend/app/db.py):** define 8 tablas en SQLAlchemy 2:
  1. `usuarios` (`id`, `correo`, `nombre`, `clave_hash`, `perfil`, `creado`)
  2. `puntos_demanda` (`id`, `nombre`, `tipo`, `lat`, `lon`, `peso`, `fuente`, `activo`)
  3. `rutas_actuales` (`id`, `nombre`, `puntos`, `aristas`, `fuente`, `creado`)
  4. `escenarios` (parámetros, estado `pendiente | ejecutando | terminado | error`, `avance`, `publicado`, resultados y relación en cascada con sus tablas hijas)
  5. `iteraciones_escenario` (instantáneas de conductividad `D` para reproducir la animación)
  6. `indicadores_escenario` (métricas calculadas por escenario)
  7. `fallas_simuladas` (registro de zonas inundadas evaluadas)
  8. `opiniones` (valoración de 1 a 5 estrellas y comentario ciudadano)
- **[`seguridad.py`](../backend/app/seguridad.py):**
  - Contraseñas derivadas con `pbkdf2_hmac("sha256", ..., 200_000)` y sal aleatoria de 16 bytes; comparación en tiempo constante (`hmac.compare_digest`).
  - Tokens JWT firmados con `HS256`.
  - Jerarquía de perfiles: `ciudadano` < `planeador` < `administrador` mediante dependencias `usuario_opcional`, `usuario_actual`, `PLANEADOR` y `ADMIN`.
- **[`servicios.py`](../backend/app/servicios.py):**
  - Cachea en memoria la red vial (`red()`), la población por esquina (`poblacion()`) y las cifras del ITER 2020 (`ciudad()`).
  - Inicializa tablas, usuarios iniciales, los 24 puntos de demanda y los escenarios semilla en el arranque.
  - Serializa las simulaciones en segundo plano mediante `_candado` (`threading.Lock`) para evitar contención de CPU.
- **[`asistente.py`](../backend/app/asistente.py):**
  - Arma un contexto estrictamente con indicadores agregados del escenario, falla activa, recomendaciones k-means y cifras del ITER 2020 (nunca envía datos personales ni de usuarios).
  - Soporta **NVIDIA** (`NVIDIA_API_KEY`, Nemotron), **Google Gemini** (`GEMINI_API_KEY`) o **Anthropic Claude** (`ANTHROPIC_API_KEY`). Si no hay clave o falla la red, usa `explicar_local` basado en reglas y palabras clave.
- **[`reporte.py`](../backend/app/reporte.py):**
  - Genera un mapa PNG en memoria con `matplotlib` (`Agg`) mostrando la red vial de fondo, los tramos propuestos con grosor proporcional a la conductividad y los puntos de demanda.
  - Construye un PDF tamaño carta con `ReportLab` incluyendo parámetros, mapa, tabla de indicadores y comparación contra referencias.
- **[`main.py`](../backend/app/main.py):** expone la API REST con compresión `GZipMiddleware` y CORS, además de servir el frontend compilado en `/` cuando existe `frontend/dist`:
  - **Usuarios y sesión:** `POST /api/auth/registro`, `POST /api/auth/login`, `GET /api/auth/yo`, `GET /api/usuarios`, `PATCH /api/usuarios/{uid}`.
  - **Sistema y presentación:** `GET /api/salud`, `GET /api/presentacion/info`, `GET /api/presentacion` (solo administrador).
  - **Red, ciudad, puntos y rutas:** `GET /api/ciudad`, `GET /api/red`, `GET /api/puntos`, `POST /api/puntos`, `PUT /api/puntos/{pid}`, `DELETE /api/puntos/{pid}`, `GET /api/rutas`, `POST /api/rutas/importar`, `DELETE /api/rutas/{rid}`.
  - **Simulaciones:** `POST /api/escenarios` (202 en segundo plano), `GET /api/escenarios`, `GET /api/escenarios/{eid}`, `GET /api/escenarios/{eid}/iteraciones`, `PATCH /api/escenarios/{eid}`, `DELETE /api/escenarios/{eid}`.
  - **Evaluación, IA, PDF y participación:** `GET /api/comparacion`, `POST /api/escenarios/{eid}/falla`, `GET /api/escenarios/{eid}/fallas`, `GET /api/escenarios/{eid}/distancia`, `GET /api/escenarios/{eid}/recomendaciones`, `POST /api/escenarios/{eid}/asistente`, `GET /api/escenarios/{eid}/reporte.pdf`, `GET /api/escenarios/{eid}/opiniones`, `POST /api/escenarios/{eid}/opiniones`.

---

### 5.3 Interfaz web (`frontend/src/`)

- **[`App.jsx`](../frontend/src/App.jsx):** controla la sesión JWT, el estado global y las 6 vistas:
  - **Explorar** *(todos)*: selector de escenario, mapa, barra de animación de iteraciones (reproducir/pausar/velocidad), tarjeta «Ciudad del Carmen en cifras», clic en cualquier punto del mapa para medir distancia a la red (≤ 500 m), opiniones ciudadanas y descarga de PDF (planeador/admin).
  - **Simular** *(planeador y administrador)*: creación de escenarios en modo *Red de camión urbano* o *Personalizado* con barra de progreso.
  - **Comparar** *(todos)*: tabla y contraste contra árbol mínimo, red vial completa y rutas actuales.
  - **Fallas** *(todos)*: ajuste de radio de inundación (m), clic sobre el mapa para simular cierre de calles y visualización de tramos críticos (puentes).
  - **IA** *(todos para asistente; planeador/admin para recomendador)*: cálculo de hasta `k` paradas sugeridas con radio de 500 m y chat explicativo.
  - **Administrar** *(solo administrador)*: alta/edición/activación de puntos de demanda, importación CSV de rutas actuales y gestión de perfiles de usuario.
- **[`Mapa.jsx`](../frontend/src/Mapa.jsx):** componente Leaflet con `L.canvas` y capas separadas (`base`, `rutas`, `red`, `fallas`, `puntos`, `marca`, `ia`) para actualizar más de 1,600 tramos durante la animación sin recrear elementos DOM.
- **[`api.js`](../frontend/src/api.js):** wrapper sobre `fetch` hacia `/api`, manejo de `FormData`, descargas binarias (PDF) y persistencia de sesión en `localStorage`.

---

### 5.4 Datos, scripts ETL y notebook (`datos/`, `scripts/`, `notebooks/`)

- **`datos/`:**
  - `grafo_carmen.json`: 757 nodos y 1,618 tramos vehiculares de Ciudad del Carmen (agrupación de intersecciones en celdas de 180 m).
  - `puntos_demanda.csv`: 24 puntos de demanda (colonias, equipamientos y accesos) ubicados con Nominatim y ponderados con INEGI 2020.
  - `poblacion_esquinas.json`: población distribuida por nodo del grafo a partir de las 54 AGEB urbanas (191,238 habitantes).
  - `iter_campeche_2020.csv`: ITER 2020 de Campeche normalizado (localidad `040030001` para Ciudad del Carmen, 54.2 % de viviendas sin automóvil).
  - `escenarios_semilla.json`: escenarios y falla precalculados para demostración inicial.
  - `ejemplo_formato_rutas.csv`: plantilla `ruta, orden, lat, lon` para importación.
- **`scripts/`:**
  - `descargar_osm.py`: descarga 15 teselas `.osm` desde la API pública de OpenStreetMap respetando pausas de 1.5 s.
  - `construir_grafo.py`: procesa las teselas `.osm` y construye `datos/grafo_carmen.json`.
  - `pesos_inegi.py`: cruza AGEB urbanas y Marco Geoestadístico 2020 del INEGI para asignar pesos a colonias y generar `poblacion_esquinas.json`.
  - `normalizar_iter.py`: limpia claves (`CVEGEO`) y coordenadas del ITER 2020 de Campeche.
  - `precalcular_escenarios.py`: genera `escenarios_semilla.json` con la simulación base y la falla de 200 m en Calle 21.
  - `analizar_cobertura.py`: analiza huecos a más de 500 m y evalúa puntos nuevos en memoria.
  - `validar_recomendador.py`: compara el recomendador k-means (20.2 km y 95.0 % de cobertura poblacional) frente a 5 puntos manuales (24.5 km y 96.6 %).
  - `migrar_datos.py`: migra las 8 tablas entre bases de datos (ej. SQLite → Supabase) y registra conteos en `datos/bitacora_migracion.csv`.
  - `crear_notebook.py`: genera [`notebooks/prueba_de_concepto_physarum.ipynb`](../notebooks/prueba_de_concepto_physarum.ipynb).

---

## 6. Pruebas, CI/CD y despliegue

- **Pruebas automatizadas (`backend/tests/`):**
  - [`test_motor.py`](../backend/tests/test_motor.py): conservación de flujo (Kirchhoff), equivalencia entre gradiente conjugado y LU directo, convergencia al camino de Dijkstra, reproducibilidad, efecto de $\mu$, reparación tras poda, indicadores y fallas.
  - [`test_ia.py`](../backend/tests/test_ia.py): k-means ponderado, priorización de zonas sin cobertura, asistente local por reglas y respaldo ante fallos de NVIDIA/Gemini.
  - [`test_api.py`](../backend/tests/test_api.py): endpoints de salud, red, ITER, autenticación, matriz de permisos por perfil, CRUD de puntos, simulación completa, opiniones, importación CSV y acceso restringido a presentación.
  - Ejecución local:
    ```bash
    cd backend
    pytest --cov=app
    ```
- **Integración continua ([`.github/workflows/pruebas.yml`](../.github/workflows/pruebas.yml)):** en cada `push` o `pull_request`, instala dependencias de Python 3.12, ejecuta `pytest --cov=app --cov-fail-under=70` y compila el frontend en Node 20 (`npm ci && npm run build`).
- **Despliegue:**
  - Local rápido en Windows: doble clic en [`INICIAR_RUTACARMEN.bat`](../INICIAR_RUTACARMEN.bat) (o [`INICIAR_RUTACARMEN.command`](../INICIAR_RUTACARMEN.command) en macOS).
  - Contenedor único: `docker compose up -d` usando [`Dockerfile`](../Dockerfile) y [`docker-compose.yml`](../docker-compose.yml).
  - Nube: PostgreSQL en Supabase ([`supabase/migracion.sql`](../supabase/migracion.sql) con RLS activo), API + estáticos en Render y frontend opcional en Vercel.

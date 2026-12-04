# Documentación Técnica Completa y Responsabilidades — RutaCarmen (v1.6)

Sistema web de apoyo a la planeación de la red de camión urbano en Ciudad del Carmen, Campeche, basado en el modelo bioinspirado de adaptación de redes del moho *Physarum polycephalum* (Tero et al., 2010), cartografía real de OpenStreetMap, datos demográficos del Censo 2020 (INEGI) e inteligencia artificial.

---

## 1. Ficha académica

| Campo | Valor |
| --- | --- |
| **Institución** | Universidad Autónoma del Carmen |
| **Programa educativo** | Ingeniería de Software |
| **Asignatura** | Tecnología Emergente |
| **Docente** | Dra. Elvia Elvira Morales Turrubiates |
| **Versión documentada** | 1.6 (API en `main.py`: `1.1.0`; frontend `package.json`: `1.0.0`) |

---

## 2. Equipo y quién hizo cada cosa

La distribución de responsabilidades y horas-persona (`87.2 h` = `20 %` cada integrante; total `436.0 h`), desglosada también en [`partes_individuales/`](../partes_individuales/README.md), se detalla a continuación:

| Integrante | Rol | Responsabilidades y módulos cubiertos |
| --- | --- | --- |
| **Alan Daniel Matuz Enríquez** | Líder de implantación y gestión (Product Owner) | Plan del proyecto v1.3, administración del repositorio ([`README.md`](../README.md), [`.gitignore`](../.gitignore), [`DOCUMENTACION_TECNICA.md`](DOCUMENTACION_TECNICA.md)), prueba de concepto ([`notebooks/prueba_de_concepto_physarum.ipynb`](../notebooks/prueba_de_concepto_physarum.ipynb), [`scripts/crear_notebook.py`](../scripts/crear_notebook.py), informe PoC PDF), descarga OSM ([`scripts/descargar_osm.py`](../scripts/descargar_osm.py), `datos/osm_teselas/`), 24 puntos de demanda ([`datos/puntos_demanda.csv`](../datos/puntos_demanda.csv), [`datos/geocodificacion_nominatim.json`](../datos/geocodificacion_nominatim.json)), formato CSV y escenarios semilla ([`scripts/precalcular_escenarios.py`](../scripts/precalcular_escenarios.py), [`datos/escenarios_semilla.json`](../datos/escenarios_semilla.json)). |
| **Gael Alberto Vázquez Velázquez** | Ingeniero tecnológico de despliegue | Arquitectura y modelo E-R (`E03`, PDF de Arquitectura), API REST FastAPI ([`backend/app/main.py`](../backend/app/main.py), [`servicios.py`](../backend/app/servicios.py)), configuración ([`config.py`](../backend/app/config.py), [`.env.ejemplo`](../.env.ejemplo)), esquema ORM ([`db.py`](../backend/app/db.py)), autenticación JWT y control por perfiles ([`seguridad.py`](../backend/app/seguridad.py)), Supabase RLS ([`supabase/migracion.sql`](../supabase/migracion.sql)), contenedorización ([`Dockerfile`](../Dockerfile), [`docker-compose.yml`](../docker-compose.yml), [`.dockerignore`](../.dockerignore)) y lanzadores locales (`INICIAR_RUTACARMEN.bat`, `INICIAR_RUTACARMEN.command`). |
| **Carlos Rafael Méndez González** | Especialista funcional y configuración | Interfaz web en React 18 + Vite ([`frontend/src/App.jsx`](../frontend/src/App.jsx), [`api.js`](../frontend/src/api.js), [`estilos.css`](../frontend/src/estilos.css), [`main.jsx`](../frontend/src/main.jsx), compilación `frontend/dist/`), mapa interactivo Leaflet con animación ([`frontend/src/Mapa.jsx`](../frontend/src/Mapa.jsx)), vistas *Explorar*, *Simular*, *Comparar*, *Fallas* y *IA*, más el asistente explicativo con NVIDIA/Gemini/Claude y respaldo local ([`backend/app/asistente.py`](../backend/app/asistente.py)). |
| **Alison Verónica Cabral Rodríguez** | Analista de operación y conversión | Núcleo matemático, geográfico e IA analítica: grafo vial NumPy ([`backend/app/motor/red.py`](../backend/app/motor/red.py)), motor *Physarum* ([`physarum.py`](../backend/app/motor/physarum.py)), indicadores ([`indicadores.py`](../backend/app/motor/indicadores.py)), fallas por inundación ([`fallas.py`](../backend/app/motor/fallas.py)), recomendador k-means ([`recomendador.py`](../backend/app/motor/recomendador.py)), construcción del grafo ([`scripts/construir_grafo.py`](../scripts/construir_grafo.py), `datos/grafo_carmen.json`), normalización y pesos INEGI 2020 ([`normalizar_iter.py`](../scripts/normalizar_iter.py), [`pesos_inegi.py`](../scripts/pesos_inegi.py)), análisis de cobertura ([`analizar_cobertura.py`](../scripts/analizar_cobertura.py)) y migración de datos ([`migrar_datos.py`](../scripts/migrar_datos.py)). |
| **Gabriel Ernesto González Palomo** | Diseñador de capacitación (Scrum Master y calidad) | Pruebas automatizadas ([`backend/tests/test_motor.py`](../backend/tests/test_motor.py), [`test_ia.py`](../backend/tests/test_ia.py), [`test_api.py`](../backend/tests/test_api.py), `pytest.ini`, `requirements-dev.txt`), CI con GitHub Actions ([`.github/workflows/pruebas.yml`](../.github/workflows/pruebas.yml)), validación del recomendador ([`scripts/validar_recomendador.py`](../scripts/validar_recomendador.py), `datos/validacion_ia.json`), generador de reportes PDF ([`backend/app/reporte.py`](../backend/app/reporte.py)), referencia API ([`API_REFERENCIA.md`](API_REFERENCIA.md)) y kit de capacitación con manuales y capturas (`manual_de_usuario.md`, `Manual de Usuario - RutaCarmen v1.6.pdf`, `Manual_Tecnico_RutaCarmen_v1.6.docx`, `docs/img/`). |

> **Nota de trazabilidad:** El repositorio principal reúne el proyecto integrado en la raíz y conserva en [`partes_individuales/`](../partes_individuales/README.md) los archivos y bitácoras (`LEEME_*.txt`) separados por integrante.

---

## 3. Problema, alcance y límites explícitos

En Ciudad del Carmen las rutas urbanas presentan superposición de trazos, cobertura desigual entre colonias y vulnerabilidad ante cierres viales por lluvias e inundaciones. **RutaCarmen** permite modelar y evaluar propuestas de red sobre la traza vial real de la isla.

- **Qué incluye la v1.6:** mapa vial real (OpenStreetMap), simulación *Physarum* en modo *Red de camión urbano* y *Personalizado*, animación de crecimiento y poda, indicadores cuantitativos, comparación contra árbol mínimo, red vial completa y rutas actuales importadas por CSV, simulación de zonas inundadas, medición de distancia a domicilio, recomendador de nuevas paradas con IA (k-means ponderado), asistente explicativo, opiniones ciudadanas, descarga de reporte PDF y administración de puntos/usuarios.
- **Límites explícitos:** es una herramienta de apoyo a la planeación. No incluye seguimiento GPS en tiempo real, programación de horarios o tarifas, ni sustituye estudios de ingeniería civil, ambientales, financieros o encuestas origen-destino.

---

## 4. Arquitectura de 4 capas y 9 subsistemas (`SS1`–`SS9`)

El sistema separa la preparación de datos fuera de línea, la persistencia relacional, la API con el motor de cálculo y la interfaz web interactiva:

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

| Capa | Subsistema(s) | Archivos clave | Responsabilidad |
| --- | --- | --- | --- |
| **1. Datos y ETL local** | `SS1` (ingesta), `SS9` (PoC) | `datos/*`, `scripts/*`, `notebooks/*` | Descarga teselas OSM, normaliza cifras del INEGI 2020, calcula pesos por AGEB/colonia y genera `grafo_carmen.json`, `poblacion_esquinas.json` y `escenarios_semilla.json`. |
| **2. Persistencia y seguridad** | `SS6` | `backend/app/db.py`, `seguridad.py`, `supabase/migracion.sql` | Gestiona las 8 tablas ORM (SQLite local o PostgreSQL/Supabase con RLS), contraseñas PBKDF2-SHA256 y tokens JWT HS256 por perfil. |
| **3. Backend y motor algorítmico** | `SS1`, `SS2`, `SS3`, `SS4`, `SS7` | `backend/app/main.py`, `servicios.py`, `asistente.py`, `reporte.py`, `motor/*.py` | Expone la API REST, ejecuta simulaciones en segundo plano con candado (`threading.Lock`), calcula indicadores/fallas/IA y genera PDFs. |
| **4. Frontend e infraestructura** | `SS5`, `SS8`, `SS9` | `frontend/src/*`, `Dockerfile`, `docker-compose.yml`, `.github/workflows/pruebas.yml`, `backend/tests/*` | Interfaz React + Leaflet (canvas), empaquetado Docker multi-etapa, lanzadores locales y suite de pruebas automatizadas. |

---

## 5. Flujo lógico de ejecución y toma de decisiones

Cada consulta o simulación iniciada desde la interfaz atraviesa cuatro compuertas lógicas de decisión (detalladas también en el documento anexo [Arquitectura y Flujo de Toma de Decisiones](Arquitectura%20y%20Flujo%20de%20Toma%20de%20Decisiones%20-%20RutaCarmen.pdf)):

```mermaid
flowchart TD
  A([Inicio: Usuario en React App.jsx]) --> B{¿Importa CSV de rutas propias?}
  B -- Sí --> B1[Validar CSV y ajustar rutas al grafo en servicios.py]
  B -- No --> B2[Usar grafo_carmen.json + puntos_demanda y pesos INEGI]
  B1 --> C{¿Simular falla vial / zona inundada?}
  B2 --> C
  C -- Sí --> C1[Cerrar aristas en radio_m y detectar puentes en motor/fallas.py]
  C -- No --> C2[Operar sobre red nominal en motor/red.py]
  C1 --> D[Iterar flujo y conductividad D_ij en motor/physarum.py]
  C2 --> D
  D --> E{¿Convergió ΔD < tolerancia o max_iter?}
  E -- No --> D
  E -- Sí --> F[Podar, reparar y evaluar indicadores en motor/indicadores.py]
  F --> G{¿Solicita recomendación k-means o asistente IA?}
  G -- Sí --> G1[Ejecutar motor/recomendador.py y/o app/asistente.py]
  G -- No --> G2[Devolver JSON de aristas, conductividad e indicadores]
  G1 --> H([Renderizar en Mapa.jsx y paneles])
  G2 --> H
```

---

## 6. Explicación detallada de cada módulo de código

### 6.1 Motor bioinspirado, evaluación e IA (`backend/app/motor/`)

1. **[`red.py`](../backend/app/motor/red.py) (`RedVial`)**
   - Almacena nodos (`lat`, `lon`, coordenadas proyectadas `xy` en metros respecto al centroide de la isla) y aristas no dirigidas (`u`, `v`, longitud `L` en metros, `tipo`, `nombre`).
   - Valida que los `id` de nodo sean consecutivos de `0` a `n - 1`.
   - Provee `nodo_mas_cercano(lat, lon)` y `muestras_aristas(aristas, paso_m=50.0)` apoyados en `scipy.spatial.cKDTree`.

2. **[`physarum.py`](../backend/app/motor/physarum.py) (`Parametros`, `simular`, `MODOS`)**
   - Modela cada tramo como un tubo de longitud $L_{ij}$ y conductividad $D_{ij}$. En cada paso resuelve el sistema de Kirchhoff:
     $$\sum_j \frac{D_{ij}}{L_{ij}}(p_i - p_j) = b_i$$
   - Calcula el caudal $Q_{ij} = \frac{D_{ij}}{L_{ij}}(p_i - p_j)$ y actualiza por Euler:
     $$D_{ij} \leftarrow D_{ij} + dt \cdot \left(\frac{|Q_{ij}|^\mu}{1 + |Q_{ij}|^\mu} - D_{ij}\right)$$
   - **Estrategias:** `"promedio"` *(predeterminada, resuelve todas las fuentes en una sola factorización LU dispersa `splu` por iteración)* y `"aleatoria"` *(una fuente al azar por iteración con gradiente conjugado `cg` y precondicionador de Jacobi, con respaldo LU)*.
   - **Rangos validados en `Parametros.validar()`:** `mu` $\in [0.5, 4.0]$, `I0` $\in [0.05, 50]$, `iteraciones` $\in [10, 3000]$, `dt` $\in [0.01, 1.0]$, `umbral` $\in (0, 1)$.
   - En modo `"camiones"` fija $\mu = 1.5$, $I_0 = 3.0$, logrando tolerancia a fallas de `0.875` (caminos de respaldo ante cierres).
   - Al terminar, poda tramos por debajo de `umbral * max(D)`, elimina ramas muertas sin demanda y reconecta nodos aislados si la poda los desconectó.

3. **[`indicadores.py`](../backend/app/motor/indicadores.py)**
   - Calcula `longitud_km`, `distancia_media_km` (Dijkstra entre pares de demanda), `tolerancia_fallas` (fracción de aristas cuya eliminación no desconecta la demanda), `cobertura_pct` (% de intersecciones a $\le 500\text{ m}$ de la red), `costo_relativo` y `eficiencia_relativa`.
   - Calcula dos líneas base de referencia: **Árbol mínimo** (Steiner aproximado sobre el grafo) y **Red vial completa** (`192.8 km`), además de ajustar rutas importadas a las calles del grafo.

4. **[`fallas.py`](../backend/app/motor/fallas.py)**
   - `aristas_en_radio`: proyecta segmentos para identificar tramos dentro del círculo de radio `radio_m` (hasta `2000 m`).
   - `aristas_criticas`: encuentra aristas puente mediante `nx.bridges` (puntos únicos de falla).
   - `simular_falla`: mide nodos desconectados, aumento de distancia media y cobertura útil tras el cierre.

5. **[`recomendador.py`](../backend/app/motor/recomendador.py)**
   - Identifica intersecciones a más de `500 m` de la red propuesta (`esquinas_sin_cobertura`).
   - Ejecuta **k-means++ ponderado con algoritmo de Lloyd** usando la población por nodo de `datos/poblacion_esquinas.json`.
   - Proyecta cada centroide a la esquina real más cercana y estima la población nueva cubierta dentro de `500 m`. Corre sin internet usando NumPy y SciPy.

### 6.2 Backend, base de datos, seguridad, asistente y PDF (`backend/app/`)

- **[`config.py`](../backend/app/config.py):** carga `.env` y define rutas a `datos/`, `frontend/dist`, `DATABASE_URL`, `JWT_SECRETO`, `JWT_HORAS`, credenciales iniciales y `ORIGENES_CORS`.
- **[`db.py`](../backend/app/db.py):** define las 8 tablas SQLAlchemy (modo síncrono con `Session`, `check_same_thread=False` para SQLite y `pool_pre_ping=True` para PostgreSQL).
- **[`seguridad.py`](../backend/app/seguridad.py):** hash `PBKDF2-HMAC-SHA256` (`200,000` iteraciones + sal de 16 bytes), JWT `HS256` y dependencias por rol (`usuario_opcional`, `usuario_actual`, `PLANEADOR`, `ADMIN`).
- **[`servicios.py`](../backend/app/servicios.py):** cachea `red()`, `poblacion()` y `ciudad()` con `@lru_cache`, inicializa datos semilla al arrancar y serializa simulaciones en segundo plano mediante `threading.Lock`.
- **[`asistente.py`](../backend/app/asistente.py):** construye contexto únicamente con métricas agregadas e indicadores INEGI (nunca datos personales). Soporta **NVIDIA** (`NVIDIA_API_KEY`), **Gemini** (`GEMINI_API_KEY`) y **Claude** (`ANTHROPIC_API_KEY`), con respaldo automático a `explicar_local` por reglas.
- **[`reporte.py`](../backend/app/reporte.py):** renderiza mapa PNG en memoria (`matplotlib` backend `Agg`) y arma un PDF tamaño carta con `ReportLab`.
- **[`main.py`](../backend/app/main.py):** expone los 29 endpoints `/api/...` (documentados en detalle en [API_REFERENCIA.md](API_REFERENCIA.md)) y sirve la SPA compilada desde `frontend/dist`.

### 6.3 Modelo relacional de base de datos (`db.py` y `supabase/migracion.sql`)

```mermaid
erDiagram
  usuarios ||--o{ escenarios : "crea (creado_por)"
  usuarios ||--o{ opiniones : "escribe"
  escenarios ||--o{ iteraciones_escenario : "guarda cuadros"
  escenarios ||--|| indicadores_escenario : "tiene métricas"
  escenarios ||--o{ fallas_simuladas : "evalúa"
  escenarios ||--o{ opiniones : "recibe"
  puntos_demanda {
    int id PK
    string nombre
    string tipo
    float lat
    float lon
    float peso
    bool activo
  }
  rutas_actuales {
    int id PK
    string nombre
    json puntos
    json aristas
  }
```

En Supabase (`supabase/migracion.sql`), las 8 tablas tienen **Row Level Security (RLS)** activado: toda escritura pasa por la API con el rol `postgres`, mientras que la clave pública `anon` solo puede leer puntos activos, rutas y escenarios publicados (y nunca la tabla `usuarios`).

### 6.4 Interfaz web (`frontend/src/`)

- **[`App.jsx`](../frontend/src/App.jsx):** maneja sesión JWT, estado global y las 6 vistas (`Explorar`, `Simular`, `Comparar`, `Fallas`, `IA`, `Administrar`).
- **[`Mapa.jsx`](../frontend/src/Mapa.jsx):** instancia Leaflet con `L.canvas` y 7 capas independientes (`base`, `rutas`, `red`, `fallas`, `puntos`, `marca`, `ia`) para animar >1,600 tramos fluidamente.
- **[`api.js`](../frontend/src/api.js):** cliente `fetch` para `/api`, subida de CSV por `FormData`, descarga binaria de PDF y persistencia en `localStorage`.

---

## 7. Tubería ETL de datos y reconciliación con documentos previos

El flujo real de preparación de datos en la versión 1.6 consta de los scripts en `scripts/`:

1. **`descargar_osm.py`** → descarga 15 teselas XML (`datos/osm_teselas/t00.osm` a `t14.osm`) desde la API pública de OpenStreetMap (pausa de `1.5 s` por petición).
2. **`construir_grafo.py`** → procesa las teselas e intersecciones (agrupación en celdas de `180 m`) y genera `datos/grafo_carmen.json` (`757` nodos, `1,618` tramos no dirigidos).
3. **`normalizar_iter.py`** → normaliza el ITER 2020 de Campeche (`datos/iter_campeche_2020.csv`: `2,800` filas × `288` columnas; clave de Ciudad del Carmen `040030001`, `191,238` habitantes y `54.2 %` de viviendas sin automóvil).
4. **`pesos_inegi.py`** → cruza las `54` AGEB urbanas del Censo 2020 y el Marco Geoestadístico con las `18` colonias; actualiza pesos en `datos/puntos_demanda.csv` y genera `datos/pesos_inegi.json` y `datos/poblacion_esquinas.json`.
5. **`analizar_cobertura.py`** → detecta esquinas a más de `500 m` de la red (`datos/huecos_cobertura.json`) y evalúa simulaciones en memoria.
6. **`precalcular_escenarios.py`** → genera `datos/escenarios_semilla.json` (propuesta base de `17.5 km` y falla de `200 m` en Calle 21).
7. **`validar_recomendador.py`** → valida el k-means frente a puntos manuales (`datos/validacion_ia.json`).
8. **`migrar_datos.py`** → migra las 8 tablas entre bases de datos (ej. SQLite → Supabase) y escribe `datos/bitacora_migracion.csv`.
9. **`crear_notebook.py`** → genera `notebooks/prueba_de_concepto_physarum.ipynb`.

> **Aclaración técnica respecto a los PDFs anexos de Semana 2, Semana 3 y Manual de Usuario:**
> - Los documentos anexos en `docs/` ([Arquitectura y Flujo de Toma de Decisiones](Arquitectura%20y%20Flujo%20de%20Toma%20de%20Decisiones%20-%20RutaCarmen.pdf), [Documento Técnico - Prueba de Concepto](Documento%20T%C3%A9cnico%20-%20Prueba%20de%20Concepto%20RutaCarmen.pdf) y [Manual de Usuario en PDF](Manual%20de%20Usuario%20-%20RutaCarmen%20v1.6.pdf)) incluyen diagramas conceptuales, ejemplos ilustrativos y una vista operativa general.
> - En la implementación real de la versión 1.6: (a) `db.py` utiliza sesiones **síncronas** de SQLAlchemy (`Sesion`); (b) `construir_grafo.py` construye un grafo **no dirigido** en `grafo_carmen.json`; (c) `normalizar_iter.py` genera `iter_campeche_2020.csv` mientras que `pesos_inegi.py` genera `poblacion_esquinas.json` y `pesos_inegi.json`; (d) el radio de accesibilidad peatonal configurado en `indicadores.py`, `recomendador.py`, `analizar_cobertura.py` y `App.jsx` es de **`500 m`** (en lugar de `400 m`); y (e) las columnas reales del CSV de rutas en `datos/ejemplo_formato_rutas.csv` y `docs/manual_de_usuario.md` son `ruta,orden,lat,lon`.

---

## 8. Estructura completa del repositorio

```text
rutacarmen/
├── .github/workflows/pruebas.yml     # CI: pytest (Python 3.12, >=70% cov) + vite build (Node 20)
├── .env.ejemplo                      # Plantilla de variables de entorno
├── .gitignore / .dockerignore
├── Dockerfile / docker-compose.yml   # Imagen multi-etapa (Node 20 + Python 3.12)
├── INICIAR_RUTACARMEN.bat / .command # Lanzadores locales (Windows / macOS)
├── README.md                         # Portada del proyecto, instalación y resumen del equipo
├── backend/
│   ├── pytest.ini
│   ├── requirements.txt / requirements-dev.txt
│   ├── app/
│   │   ├── config.py                 # Lectura de .env y rutas del proyecto
│   │   ├── db.py                     # 8 tablas ORM (SQLAlchemy 2)
│   │   ├── seguridad.py              # PBKDF2-SHA256 + JWT HS256 + RBAC por perfil
│   │   ├── servicios.py              # Caché, semillas, lock de simulaciones y parser CSV
│   │   ├── asistente.py              # Explicador LLM (NVIDIA/Gemini/Claude) + respaldo local
│   │   ├── reporte.py                # Mapa Matplotlib + PDF ReportLab
│   │   ├── main.py                   # API REST FastAPI (29 rutas) + entrega SPA
│   │   └── motor/
│   │       ├── red.py                # SS1: RedVial en NumPy + cKDTree
│   │       ├── physarum.py           # SS2: Solver Kirchhoff (splu/cg), Euler, poda y reparación
│   │       ├── indicadores.py        # SS3: Longitud, distancia media, FT, cobertura y Steiner
│   │       ├── fallas.py             # SS4: Cierre por radio, puentes y distancia a domicilio
│   │       └── recomendador.py       # IA: k-means++ ponderado por población INEGI
│   └── tests/
│       ├── test_motor.py             # 17 funciones de prueba (Kirchhoff, Dijkstra, fallas, poda)
│       ├── test_ia.py                # 8 funciones de prueba (k-means y proveedores LLM)
│       └── test_api.py               # 13 funciones de prueba (permisos, simulación, CSV, PDF, IA)
├── frontend/
│   ├── index.html / package.json / vite.config.js
│   ├── public/favicon.svg
│   └── src/
│       ├── main.jsx / estilos.css
│       ├── api.js                    # Cliente REST + sesión en localStorage
│       ├── Mapa.jsx                  # Mapa Leaflet (canvas + 7 capas)
│       └── App.jsx                   # 6 vistas por perfil y animación
├── datos/                            # Grafo OSM, INEGI 2020, semillas y resultados precalculados
├── scripts/                          # 9 scripts ETL, análisis de cobertura, validación y migración
├── notebooks/                        # prueba_de_concepto_physarum.ipynb
├── supabase/migracion.sql            # Esquema PostgreSQL + políticas RLS
└── docs/                             # Manuales, PDFs de entregables, API_REFERENCIA.md y este documento
```

---

## 9. Pruebas automatizadas y verificación

La suite cubre **42 casos de prueba** (expandidos por parametrización desde `test_motor.py`, `test_ia.py` y `test_api.py`):

```bash
cd backend
pip install -r requirements-dev.txt
pytest --cov=app
```

En GitHub Actions (`.github/workflows/pruebas.yml`), cada `push` y `pull_request` ejecuta automáticamente `pytest --cov=app --cov-fail-under=70` en el backend y `npm ci && npm run build` en el frontend.

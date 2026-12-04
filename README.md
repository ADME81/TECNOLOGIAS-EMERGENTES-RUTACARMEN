# RutaCarmen

Sistema web que propone y evalúa la red de camión urbano para Ciudad del Carmen, Campeche, con el modelo de adaptación de redes del moho *Physarum polycephalum* (Tero et al., 2010).

Proyecto final de **Tecnología Emergente** · Ingeniería de Software · Universidad Autónoma del Carmen.
Docente: **Dra. Elvia Elvira Morales Turrubiates**.

> Documentación detallada del código, subsistemas y aportaciones por integrante en [docs/DOCUMENTACION_TECNICA.md](docs/DOCUMENTACION_TECNICA.md) y guía de uso por perfil en [docs/manual_de_usuario.md](docs/manual_de_usuario.md).

![Vista principal](docs/img/explorar.png)

## Qué hace

| Función | Historia de usuario | Dónde |
| --- | --- | --- |
| Mapa vial real de la isla con 24 puntos de demanda | HU02 | Explorar |
| Simulación del moho para la red de camión urbano o con parámetros propios |
| Recomendador de paradas con IA (k-means) y asistente que explica cada escenario | HU04, HU05 | Simular |
| Animación del crecimiento y la poda de la red, con pausa y velocidad | HU06 | Barra inferior del mapa |
| Indicadores de longitud, distancia media, tolerancia a fallas y cobertura | HU07 | Explorar |
| Comparación entre escenarios, el árbol mínimo, la red vial completa y las rutas actuales | HU08 | Comparar |
| Zona inundada sobre el mapa y efecto en la conectividad | HU09 | Fallas |
| Distancia de cualquier domicilio a la red propuesta | HU10 | Explorar (clic en el mapa) |
| Opiniones ciudadanas sobre escenarios publicados | HU11 | Explorar |
| Reporte PDF del escenario | HU12 | Explorar |
| Alta, edición y baja de puntos de demanda; importación de rutas por CSV; perfiles de usuario | HU01, HU03, HU13 | Administrar |

### Resultado con los datos actuales

Con los pesos de población del Censo 2020 del INEGI:

| Indicador | Red de camión urbano | Árbol mínimo (referencia) | Red vial completa (referencia) |
| --- | --- | --- | --- |
| Longitud de la red (km) | 17.5 | 11.8 | 192.8 |
| Distancia media entre puntos (km) | 1.99 | 2.82 | 1.89 |
| Tolerancia a fallas (0 a 1) | 0.875 | 0.00 | 0.97 |
| Cobertura a 500 m (%) | 85.1 | 72.5 | 100.0 |
| Iteraciones hasta converger | 175 | — | — |

Con una zona inundada de 200 m sobre la Calle 21, la red de camión urbano mantiene conectados los 24 puntos, con un aumento de 8.3 % en la distancia media. Con 5 puntos de demanda más en los huecos de cobertura, la red llega a 95.9 % con 24.5 km.

**Pesos de los puntos.** `scripts/pesos_inegi.py` toma el Censo 2020 por AGEB urbana y el Marco Geoestadístico 2020 de Campeche (INEGI): 54 AGEB de Ciudad del Carmen con 191,238 habitantes. Cada AGEB se asigna a la colonia más cercana a su centro y el peso es la población de la colonia entre el promedio de las 18 colonias (mínimo 0.2). Equipamientos y accesos pesan 1.0. Los pesos se pueden editar en Administrar → Puntos de demanda.

**Cifras de la ciudad.** `scripts/normalizar_iter.py` normaliza el ITER 2020 del INEGI (resultados por localidad) de Campeche: repone los ceros de las claves, convierte las coordenadas a grados decimales y deja vacíos los datos reservados (`*`). El resultado, `datos/iter_campeche_2020.csv`, alimenta la ruta `GET /api/ciudad` y la tarjeta «Ciudad del Carmen en cifras» de Explorar: 191,238 habitantes (igual a la suma de los 54 AGEB) y 54.2 % de viviendas sin automóvil. No cambia los pesos ni los resultados del modelo.

## Instalación

### En Windows con doble clic

Ejecuta `INICIAR_RUTACARMEN.bat`. Crea `backend\.venv` con `py`, instala las dependencias la primera vez, abre http://localhost:8000 y deja el servidor corriendo en esa ventana. No necesita Node ni Docker porque la interfaz ya viene compilada en `frontend/dist`.

### Con Docker (un solo comando)

```bash
cp .env.ejemplo .env        # cambia JWT_SECRETO y las contraseñas
docker compose up -d
```

Abre http://localhost:8000. La documentación de la API queda en http://localhost:8000/docs.

### Para desarrollo

Requisitos: Python 3.11 o superior y Node.js 20.

```bash
# API
cd backend
pip install -r requirements-dev.txt
uvicorn app.main:app --reload          # http://localhost:8000

# Interfaz (otra terminal)
cd frontend
npm install
npm run dev                            # http://localhost:5173
```

### Cuentas iniciales

Se crean la primera vez que arranca la API si no existe ningún usuario. Cámbialas en `.env` antes de instalar.

| Perfil | Correo | Contraseña |
| --- | --- | --- |
| Administrador | admin@rutacarmen.mx | Admin2026! |
| Planeador municipal | planeador@rutacarmen.mx | Planeador2026! |

Cualquier persona puede crear una cuenta de ciudadano desde la interfaz.

### Despliegue en la nube (Vercel, Render y Supabase)

1. **Supabase:** crea un proyecto, ejecuta `supabase/migracion.sql` en el editor SQL y copia la cadena de conexión "Session pooler".
2. **Render:** crea un Web Service desde el repositorio con el `Dockerfile` y define `DATABASE_URL` (cambia `postgresql://` por `postgresql+psycopg://`), `JWT_SECRETO` y `ORIGENES_CORS`.
3. **Vercel** (opcional, solo si quieres la interfaz aparte): directorio `frontend`, comando `npm run build`, salida `dist`, y una regla de reescritura de `/api/*` hacia la URL de Render. Si no, Render ya sirve la interfaz.

## Presentación del proyecto (solo administradores)

La página de presentación (`docs/presentacion/rutacarmen.html`: plan, archivos, sistema funcionando y consola) se sirve por la API:

| Ruta | Perfil | Respuesta |
|---|---|---|
| `GET /api/presentacion/info` | Administrador | `{disponible, archivo, tamano_kb, actualizada}` |
| `GET /api/presentacion` | Administrador | La página en HTML |

Con sesión de administrador aparece el botón *Presentación del proyecto · Abrir* al inicio de la vista Explorar. Con otro perfil el botón no se muestra y la API responde 401 o 403. La ubicación del archivo se puede cambiar con la variable `RUTACARMEN_PRESENTACION`.

## Arquitectura

```mermaid
flowchart LR
  U[Ciudadano · Planeador · Administrador] --> SS5[SS5 Interfaz React + Leaflet]
  SS5 -- HTTPS / JSON --> SS7[SS7 API FastAPI]
  SS7 --> SS2[SS2 Motor Physarum]
  SS7 --> SS3[SS3 Evaluación]
  SS7 --> SS4[SS4 Fallas]
  SS2 --> SS1[SS1 Grafo vial y demanda]
  SS3 --> SS1
  SS4 --> SS1
  SS7 --> SS6[(SS6 PostgreSQL / Supabase o SQLite)]
  OSM[OpenStreetMap · Nominatim] -. scripts .-> SS1
```

| Carpeta | Subsistema | Contenido |
| --- | --- | --- |
| `backend/app/motor/red.py` | SS1 | Grafo vial en arreglos NumPy, búsqueda del nodo más cercano |
| `backend/app/motor/physarum.py` | SS2 | Modelo de Tero et al., sistema de Kirchhoff, poda y reparación |
| `backend/app/motor/indicadores.py` | SS3 | Indicadores, árbol mínimo de referencia, ajuste de rutas capturadas |
| `backend/app/motor/fallas.py` | SS4 | Zonas inundadas, tramos críticos, distancia a la red |
| `frontend/src` | SS5 | Interfaz web |
| `backend/app/db.py`, `seguridad.py`, `supabase/` | SS6 | Tablas, JWT por perfil, políticas RLS |
| `backend/app/main.py`, `servicios.py` | SS7 | API REST y simulaciones en segundo plano |
| `Dockerfile`, `docker-compose.yml` | SS8 | Empaquetado e instalación |
| `backend/tests`, `notebooks`, `docs` | SS9 | Pruebas, prueba de concepto y manual |

## El modelo

Cada calle es un tubo de longitud L y conductividad D. En cada iteración, cada punto de demanda inyecta un flujo I₀ que los demás puntos reciben en proporción a su peso. Las presiones salen del sistema de Kirchhoff

    Σⱼ (Dᵢⱼ / Lᵢⱼ)(pᵢ − pⱼ) = bᵢ

el flujo por tubo es Qᵢⱼ = (Dᵢⱼ / Lᵢⱼ)(pᵢ − pⱼ), y la conductividad se actualiza con Euler:

    Dᵢⱼ ← Dᵢⱼ + dt · ( |Qᵢⱼ|^μ / (1 + |Qᵢⱼ|^μ) − Dᵢⱼ )

Los tubos que transportan mucho flujo engordan y los demás desaparecen. Al converger, se podan los tubos con conductividad menor al 5 % de la máxima y las ramas que no llevan a ningún punto.

- **Estrategia "promedio"** (predeterminada): resuelve las fuentes con una sola factorización LU por iteración y promedia su efecto. Es determinista y converge en menos de 200 iteraciones.
- **Estrategia "aleatoria"**: una fuente al azar por iteración, como en el artículo original. Usa gradiente conjugado con precondicionador de Jacobi.
- **μ y I₀:** la red de camión urbano usa μ = 1.5 e I₀ = 3.0; con esa competencia moderada entre tubos sobreviven caminos de respaldo (tolerancia a fallas 0.875). Valores mayores de μ dejan una red casi igual al árbol mínimo, sin alternativas ante una calle cerrada.

## Datos

| Archivo | Origen |
| --- | --- |
| `datos/grafo_carmen.json` | API de OpenStreetMap (15 teselas de la zona urbana), vías vehiculares, intersecciones agrupadas en celdas de 180 m: 757 nodos y 1,618 tramos |
| `datos/iter_campeche_2020.csv` | ITER 2020 del INEGI normalizado: una fila por localidad de Campeche (2,800 filas × 288 columnas); Ciudad del Carmen es la clave `040030001` |
| `datos/puntos_demanda.csv` | 24 puntos (colonias, equipamientos y accesos) ubicados con Nominatim; la columna `fuente_coordenadas` indica el objeto de OSM y `peso` la población relativa según el INEGI |
| `datos/escenarios_semilla.json` | Escenarios precalculados que se cargan al iniciar |
| `datos/ejemplo_formato_rutas.csv` | Formato para importar rutas; los puntos son de ejemplo, no una ruta real |

Para recalcular los pesos (descarga los archivos del INEGI a una carpeta y pásala como argumento; requiere `pip install pyshp pyproj shapely`): `python scripts/pesos_inegi.py CARPETA`.

Para regenerar el grafo: `python scripts/descargar_osm.py`, luego `python scripts/construir_grafo.py 180` y `python scripts/precalcular_escenarios.py`.

Otros scripts (se ejecutan desde `backend`):

- `python ../scripts/analizar_cobertura.py`: intersecciones a más de 500 m de la red, agrupadas por zona, y simulación en memoria con puntos de demanda nuevos.
- `python ../scripts/migrar_datos.py --origen URL --destino URL`: copia las 8 tablas a una base vacía, compara los conteos y escribe `datos/bitacora_migracion.csv`.

Datos viales © colaboradores de OpenStreetMap, licencia ODbL. Población: INEGI, Censo de Población y Vivienda 2020.

## Inteligencia artificial

La pestaña **IA** del sistema tiene dos funciones:

- **Recomendador de paradas** (`backend/app/motor/recomendador.py`, ruta `GET /api/escenarios/{id}/recomendaciones?k=5`, planeador o administrador). Aprendizaje automático no supervisado: toma las esquinas a más de 500 m de la red, las pesa con su población del Censo 2020 (`datos/poblacion_esquinas.json`, generado por `scripts/pesos_inegi.py`) y las agrupa con k-means ponderado (arranque k-means++, algoritmo de Lloyd). Cada centro se mueve a la esquina real más cercana y se estima cuánta gente quedaría a 500 m. Corre con NumPy y SciPy, sin internet.
- **Asistente** (`backend/app/asistente.py`, ruta `POST /api/escenarios/{id}/asistente`). Envía la pregunta y los indicadores del escenario (nunca datos de usuarios) a un modelo de lenguaje con instrucciones de responder solo con esos datos. Usa los modelos abiertos de **NVIDIA** con una clave gratuita (`NVIDIA_API_KEY`, modelo Nemotron 3.5 Lightning), o bien Google Gemini (`GEMINI_API_KEY`, también gratuita) o Claude (`ANTHROPIC_API_KEY`, de pago). Sin clave, sin internet o si el servicio falla, responde un explicador local por reglas.

  Para la clave gratuita de NVIDIA: entra a [build.nvidia.com](https://build.nvidia.com), crea una cuenta, pulsa *Get API Key* y copia la clave (empieza con `nvapi-`) en el archivo `.env` como `NVIDIA_API_KEY=...`. Es gratuita para pruebas y desarrollo.

  Alternativa con Google: entra a [Google AI Studio](https://aistudio.google.com/apikey) con una cuenta de Google, pulsa *Create API key* y copia la clave en el archivo `.env` como `GEMINI_API_KEY=...`. No necesita tarjeta; el plan gratuito tiene un límite de peticiones por minuto y por día, de sobra para una demostración.

Validación (`scripts/validar_recomendador.py`): con 5 paradas sugeridas por la IA la red pasa de 89.0 % a 95.0 % de la población a 500 m o menos con 2.7 km más (20.2 km); los 5 puntos del análisis manual llegan a 96.6 % con 7.0 km más (24.5 km). La IA cubre más del doble de población por kilómetro agregado.

## Pruebas

```bash
cd backend
pytest --cov=app
```

Hay 42 pruebas (unitarias del motor, de la inteligencia artificial y de integración de la API) con 96 % de cobertura. Entre ellas:

- El modelo converge al mismo camino que Dijkstra en un grafo con solución conocida.
- Se conserva el flujo en cada nodo (ley de Kirchhoff).
- El gradiente conjugado y la factorización directa dan la misma solución.
- Se respeta la matriz de permisos de los tres perfiles.

GitHub Actions ejecuta las pruebas y la compilación de la interfaz en cada push (`.github/workflows/pruebas.yml`).

## Equipo y distribución de responsabilidades

**Asignatura:** Tecnología Emergente · **Docente:** Dra. Elvia Elvira Morales Turrubiates

| Integrante | Rol en el proyecto | Módulos y entregables principales |
| --- | --- | --- |
| **Alan Daniel Matuz Enríquez** | Líder de implantación y gestión | Plan v1.3, administración del repositorio (`README.md`, `DOCUMENTACION_TECNICA.md`, `.gitignore`), PoC (`notebooks/`, `crear_notebook.py`), teselas OSM (`descargar_osm.py`), puntos de demanda (`puntos_demanda.csv`, `geocodificacion_nominatim.json`), formato CSV y `escenarios_semilla.json`. |
| **Gael Alberto Vázquez Velázquez** | Ingeniero tecnológico de despliegue | Arquitectura y modelo E-R, API REST (`backend/app/main.py`, `servicios.py`), BD y seguridad (`db.py`, `seguridad.py`, `supabase/`), configuración (`config.py`, `.env.ejemplo`), Docker y lanzadores locales. |
| **Carlos Rafael Méndez González** | Especialista funcional y configuración | Interfaz web React (`frontend/src/App.jsx`, `api.js`, `estilos.css`, `frontend/dist/`), mapa interactivo Leaflet (`Mapa.jsx`), pestaña IA y asistente explicativo (`backend/app/asistente.py`). |
| **Alison Verónica Cabral Rodríguez** | Analista de operación y conversión | Motor *Physarum* (`backend/app/motor/`), construcción del grafo vial (`construir_grafo.py`, `grafo_carmen.json`), normalización y pesos INEGI (`normalizar_iter.py`, `pesos_inegi.py`), análisis de cobertura y migración (`migrar_datos.py`). |
| **Gabriel Ernesto González Palomo** | Diseñador de capacitación (Scrum Master y calidad) | 38 pruebas automatizadas (`backend/tests/`), CI GitHub Actions (`.github/workflows/pruebas.yml`), validación del recomendador (`validar_recomendador.py`), reporte PDF (`backend/app/reporte.py`), referencia API y manuales con capturas. |

Para el detalle completo de cada archivo, arquitectura, API y responsabilidades, consulta [docs/DOCUMENTACION_TECNICA.md](docs/DOCUMENTACION_TECNICA.md). Cada entrega desglosada por integrante también está disponible en [partes_individuales/README.md](partes_individuales/README.md).

## Documentación del proyecto

- [docs/DOCUMENTACION_TECNICA.md](docs/DOCUMENTACION_TECNICA.md) — Explicación completa del proyecto, arquitectura por capas y subsistemas, diagrama de flujo y compuertas de decisión, modelo relacional, tubería ETL, estructura de archivos y responsabilidades por integrante.
- [docs/API_REFERENCIA.md](docs/API_REFERENCIA.md) — Referencia completa de los 29 endpoints REST, esquemas Pydantic, matriz de permisos por perfil y variables de entorno.
- [docs/manual_de_usuario.md](docs/manual_de_usuario.md) — Manual de uso organizado por perfil (ciudadano/visitante, planeador municipal y administrador).
- [docs/Manual de Usuario - RutaCarmen v1.6.pdf](docs/Manual%20de%20Usuario%20-%20RutaCarmen%20v1.6.pdf) — Guía operativa en PDF del sistema RutaCarmen v1.6.
- [docs/Manual_Tecnico_RutaCarmen_v1.6.docx](docs/Manual_Tecnico_RutaCarmen_v1.6.docx) — Manual técnico formal de la versión 1.6.
- [docs/Arquitectura y Flujo de Toma de Decisiones - RutaCarmen.pdf](docs/Arquitectura%20y%20Flujo%20de%20Toma%20de%20Decisiones%20-%20RutaCarmen.pdf) — Entregable de Semana 2: arquitectura por capas, pipeline ETL y reglas de decisión.
- [docs/Documento Técnico - Prueba de Concepto RutaCarmen.pdf](docs/Documento%20T%C3%A9cnico%20-%20Prueba%20de%20Concepto%20RutaCarmen.pdf) — Entregable de Semana 3: informe técnico de Prueba de Concepto (PoC).
- [docs/Plan_Proyecto_RutaCarmen_Completo_Ampliado (1).pdf](docs/Plan_Proyecto_RutaCarmen_Completo_Ampliado%20(1).pdf) — Plan del proyecto completo.

## Referencias

- Tero, A., Takagi, S., Saigusa, T., Ito, K., Bebber, D. P., Fricker, M. D., Yumiki, K., Kobayashi, R., & Nakagaki, T. (2010). Rules for biologically inspired adaptive network design. *Science, 327*(5964), 439–442.
- Nakagaki, T., Yamada, H., & Tóth, Á. (2000). Maze-solving by an amoeboid organism. *Nature, 407*, 470.
- Boeing, G. (2017). OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks. *Computers, Environment and Urban Systems, 65*, 126–139.

La red propuesta es un apoyo a la planeación y no sustituye estudios de ingeniería civil, ambientales ni financieros.

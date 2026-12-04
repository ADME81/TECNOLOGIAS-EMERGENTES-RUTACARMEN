# Referencia de la API REST — RutaCarmen

API construida con **FastAPI** (`backend/app/main.py`, versión declarada `1.1.0`). Al iniciar el servidor, la documentación interactiva queda disponible en `/docs` (Swagger UI) y `/redoc`.

---

## 1. Autenticación, perfiles y códigos de respuesta

- **Autenticación:** Token **JWT** firmado con `HS256` (`backend/app/seguridad.py`), enviado en el encabezado:
  ```http
  Authorization: Bearer <token>
  ```
- **Vigencia del token:** Configurable mediante `JWT_HORAS` (por defecto `12` horas).
- **Contraseñas:** Almacenadas con `PBKDF2-HMAC-SHA256`, `200,000` iteraciones y sal aleatoria de `16` bytes (`pbkdf2_sha256$200000$<sal>$<hash>`).
- **Compresión y CORS:** Respuestas `> 1000` bytes comprimidas con `GZipMiddleware`; orígenes permitidos configurados en `ORIGENES_CORS`.

### Códigos HTTP utilizados
| Código | Significado |
| --- | --- |
| `200` | Operación exitosa |
| `201` | Recurso creado (`registro`, `punto`, `rutas/importar`, `opiniones`) |
| `202` | Simulación aceptada y encolada en segundo plano (`POST /api/escenarios`) |
| `204` | Eliminación exitosa sin cuerpo |
| `400` | Petición inválida (ej. quitarse el propio rol de administrador) |
| `401` | Falta token o token inválido/expirado |
| `403` | Sesión válida pero sin permisos para ese perfil |
| `404` | Recurso inexistente (o escenario no publicado para visitante/ciudadano) |
| `409` | Conflicto (correo ya registrado o escenario aún no terminado) |
| `422` | Error de validación Pydantic o regla de negocio |

### Matriz de permisos por perfil

| Funcionalidad | Visitante (sin token) | Ciudadano | Planeador | Administrador |
| --- | :---: | :---: | :---: | :---: |
| Consultar `/api/salud`, `/api/ciudad`, `/api/red`, `/api/rutas` | Sí | Sí | Sí | Sí |
| Ver puntos de demanda activos | Sí | Sí | Sí | Sí |
| Ver puntos de demanda inactivos (`?todos=true`) | No | No | No | Sí |
| Consultar escenarios **publicados**, iteraciones, comparación, distancia | Sí | Sí | Sí | Sí |
| Consultar escenarios **borradores** (no publicados) | No | No | Sí | Sí |
| Simular fallas en escenario publicado (sin guardar historial) | Sí | Sí | Sí | Sí |
| Simular fallas y guardar en historial (`fallas_simuladas`) | No | No | Sí | Sí |
| Preguntar al asistente (`POST /api/escenarios/{id}/asistente`) | Sí | Sí | Sí | Sí |
| Opinar sobre escenarios publicados | No | Sí | Sí | Sí |
| Crear, publicar o borrar escenarios; recomendaciones k-means; reporte PDF | No | No | Sí | Sí |
| CRUD de puntos de demanda, importar/borrar rutas CSV, gestionar usuarios, ver presentación | No | No | No | Sí |

---

## 2. Endpoints por módulo

### 2.1 Usuarios y autenticación (`tags=["usuarios"]`)

| Método | Ruta | Perfil mínimo | Cuerpo / Parámetros | Respuesta / Notas |
| --- | --- | --- | --- | --- |
| `POST` | `/api/auth/registro` | Público | `Registro`: `correo`, `nombre` (2–120), `clave` (8–128) | `201`: `{"token", "usuario"}`. Siempre crea perfil `"ciudadano"`. `409` si el correo existe. |
| `POST` | `/api/auth/login` | Público | `Login`: `correo`, `clave` | `200`: `{"token", "usuario"}`. `401` si correo o clave son incorrectos. |
| `GET` | `/api/auth/yo` | Autenticado | — | `200`: `{"id", "correo", "nombre", "perfil"}` del usuario actual. |
| `GET` | `/api/usuarios` | Administrador | — | `200`: lista de usuarios sin `clave_hash`. |
| `PATCH` | `/api/usuarios/{uid}` | Administrador | `PerfilIn`: `perfil` (`ciudadano \| planeador \| administrador`) | `200`: usuario actualizado. `400` si intenta quitarse su propio rol de administrador. |

### 2.2 Sistema y presentación (`tags=["sistema"]`, `["presentación"]`)

| Método | Ruta | Perfil mínimo | Parámetros | Respuesta / Notas |
| --- | --- | --- | --- | --- |
| `GET` | `/api/salud` | Público | — | `200`: `{"estado": "ok", "nodos", "aristas", "perfiles"}`. Usado por `HEALTHCHECK` de Docker. |
| `GET` | `/api/presentacion/info` | Administrador | — | `200`: `{"disponible", "archivo", "tamano_kb", "actualizada"}` o `{"disponible": false}`. |
| `GET` | `/api/presentacion` | Administrador | — | `200` (`text/html`, `Cache-Control: no-store`) o `404` si no existe `docs/presentacion/rutacarmen.html`. |

### 2.3 Red vial, cifras ciudad, puntos de demanda y rutas (`tags=["red"]`)

| Método | Ruta | Perfil mínimo | Cuerpo / Parámetros | Respuesta / Notas |
| --- | --- | --- | --- | --- |
| `GET` | `/api/ciudad` | Público | — | `200`: cifras ITER 2020 de Ciudad del Carmen (`040030001`) y cruce con AGEB. |
| `GET` | `/api/red` | Público | — | `200`: red vial completa (nodos y tramos) para dibujar el mapa base. |
| `GET` | `/api/puntos` | Público / Admin | Query `todos` (`bool = false`) | `200`: lista de puntos con su `nodo` más cercano en el grafo. Solo admin ve inactivos con `todos=true`. |
| `POST` | `/api/puntos` | Administrador | `PuntoIn`: `nombre`, `tipo` (`colonia \| equipamiento \| acceso`), `lat` `[18.55, 18.75]`, `lon` `[-91.95, -91.70]`, `peso` `(0, 1e6]`, `fuente`, `activo` | `201`: `{"id"}`. |
| `PUT` | `/api/puntos/{pid}` | Administrador | `PuntoIn` | `200`: `{"id"}`. `404` si no existe. |
| `DELETE` | `/api/puntos/{pid}` | Administrador | — | `204`. Los escenarios previos conservan su copia de puntos. |
| `GET` | `/api/rutas` | Público | — | `200`: rutas actuales importadas (`id`, `nombre`, `puntos`, `aristas`, `fuente`). |
| `POST` | `/api/rutas/importar` | Administrador | Multipart `archivo` (`.csv`: `ruta, orden, lat, lon`), query `fuente` | `201`: `{"importadas"}`. Ajusta cada ruta al grafo mediante caminos más cortos. |
| `DELETE` | `/api/rutas/{rid}` | Administrador | — | `204`. |

### 2.4 Simulaciones / Escenarios (`tags=["simulación"]`)

| Método | Ruta | Perfil mínimo | Cuerpo / Parámetros | Respuesta / Notas |
| --- | --- | --- | --- | --- |
| `POST` | `/api/escenarios` | Planeador | `EscenarioIn`: `nombre` (2–120), `modo` (`camiones \| personalizado`), `parametros` (`mu`, `I0`, `iteraciones`, `dt`, `umbral`, `semilla`, `estrategia`) | `202`: `{"id", "estado": "pendiente"}`. Ejecuta en segundo plano con `BackgroundTasks` y `threading.Lock`. |
| `GET` | `/api/escenarios` | Público (publicados) / Planeador (todos) | — | `200`: resumen de escenarios ordenados del más reciente al más antiguo con sus indicadores. |
| `GET` | `/api/escenarios/{eid}` | Público (si publicado) / Planeador | — | `200`: detalle completo incluyendo `aristas`, `conductividad`, `convergencia`, `nodos_demanda`, `puntos`. |
| `GET` | `/api/escenarios/{eid}/iteraciones` | Público (si publicado) / Planeador | — | `200`: lista `[{"it", "D"}]` para animar la evolución de conductividad. |
| `PATCH` | `/api/escenarios/{eid}` | Planeador | Query `publicado` (`bool`) | `200`: `{"id", "publicado"}`. Requiere estado `"terminado"`. |
| `DELETE` | `/api/escenarios/{eid}` | Planeador | — | `204`. Elimina en cascada iteraciones, fallas, opiniones e indicadores. |

### 2.5 Evaluación, fallas y reportes (`tags=["evaluación"]`)

| Método | Ruta | Perfil mínimo | Cuerpo / Parámetros | Respuesta / Notas |
| --- | --- | --- | --- | --- |
| `GET` | `/api/comparacion` | Público (publicados) / Planeador | Query `ids` (ej. `1,2`) | `200`: filas de escenarios pedidos + `Árbol mínimo` + `Red vial completa` + `Rutas actuales capturadas` (si existen). |
| `POST` | `/api/escenarios/{eid}/falla` | Público (publicados) / Planeador | `FallaIn`: `aristas`, `lat`, `lon`, `radio_m` `(0, 2000]`, `descripcion` | `200`: conectividad resultante, puntos desconectados, aumento de distancia media y cobertura útil. Planeador/admin persisten en `fallas_simuladas`. |
| `GET` | `/api/escenarios/{eid}/fallas` | Público (publicados) / Planeador | — | `200`: historial de fallas guardadas del escenario. |
| `GET` | `/api/escenarios/{eid}/distancia` | Público (publicados) / Planeador | Query `lat`, `lon` | `200`: distancia en metros desde el punto dado hasta el tramo más cercano e indicador `dentro_de_500m`. |
| `GET` | `/api/escenarios/{eid}/reporte.pdf` | Planeador | — | `200` (`application/pdf`): descarga `escenario_{eid}.pdf` generado en memoria con Matplotlib + ReportLab. |

### 2.6 Inteligencia artificial (`tags=["inteligencia artificial"]`)

| Método | Ruta | Perfil mínimo | Cuerpo / Parámetros | Respuesta / Notas |
| --- | --- | --- | --- | --- |
| `GET` | `/api/escenarios/{eid}/recomendaciones` | Planeador | Query `k` (`1` a `12`, defecto `5`) | `200`: sugerencias de nuevas paradas por **k-means++ ponderado por población INEGI** sobre esquinas a `> 500 m`. |
| `POST` | `/api/escenarios/{eid}/asistente` | Público (publicados) / Planeador | `PreguntaIn`: `pregunta` (3–500) | `200`: respuesta en español (≤ 120 palabras) usando solo cifras del escenario/INEGI. Usa NVIDIA, Gemini o Claude si hay API key; si no, explicador local por reglas. |

### 2.7 Participación ciudadana (`tags=["participación"]`)

| Método | Ruta | Perfil mínimo | Cuerpo / Parámetros | Respuesta / Notas |
| --- | --- | --- | --- | --- |
| `GET` | `/api/escenarios/{eid}/opiniones` | Público (publicados) / Planeador | — | `200`: lista `[{"id", "valoracion", "texto", "autor", "creado"}]`. |
| `POST` | `/api/escenarios/{eid}/opiniones` | Autenticado | `OpinionIn`: `valoracion` (`1..5`), `texto` (3–1000) | `201`: `{"id"}`. Solo permitido en escenarios publicados (`422` en borradores). |

---

## 3. Variables de entorno (`.env.ejemplo` y `backend/app/config.py`)

| Variable | Valor por defecto | Descripción |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///.../rutacarmen.db` | Cadena SQLAlchemy (`postgresql+psycopg://...` para Supabase/PostgreSQL). |
| `JWT_SECRETO` | Aleatorio en cada arranque | Secreto HMAC-SHA256 para firmar tokens JWT. |
| `JWT_HORAS` | `12` | Duración de la sesión en horas. |
| `ADMIN_CORREO` / `ADMIN_CLAVE` | `admin@rutacarmen.mx` / `Admin2026!` | Cuenta inicial de administrador (creada si `usuarios` está vacía). |
| `PLANEADOR_CORREO` / `PLANEADOR_CLAVE` | `planeador@rutacarmen.mx` / `Planeador2026!` | Cuenta inicial de planeador municipal. |
| `ORIGENES_CORS` | `http://localhost:5173` | Orígenes permitidos separados por coma. |
| `NVIDIA_API_KEY` | *(opcional)* | Clave gratuita de `build.nvidia.com` (opción LLM por defecto). |
| `GEMINI_API_KEY` | *(opcional)* | Clave gratuita de Google AI Studio. |
| `ANTHROPIC_API_KEY` | *(opcional)* | Clave de Anthropic Claude. |
| `ASISTENTE_MODELO` | Según proveedor | Sobrescribe el nombre del modelo LLM. |
| `RUTACARMEN_DATOS` | `datos/` | Ruta alternativa a la carpeta de datos. |
| `RUTACARMEN_FRONTEND` | `frontend/dist/` | Ruta al bundle compilado de React. |
| `RUTACARMEN_PRESENTACION` | `docs/presentacion/rutacarmen.html` | Ruta al HTML de presentación (solo administrador). |

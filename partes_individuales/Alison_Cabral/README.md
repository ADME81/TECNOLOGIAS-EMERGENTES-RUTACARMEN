# Aportación Individual — Alison Verónica Cabral Rodríguez

- **Rol:** Analista de Operación y Conversión
- **Dedicación registrada:** `87.2 horas-persona` (`20 %` del proyecto)
- **Detalle original:** [LEEME_Alison_Cabral.txt](LEEME_Alison_Cabral.txt)

## Resumen de responsabilidades y entregables

1. **Motor bioinspirado *Physarum polycephalum* y red vial**
   - Carga del grafo en arreglos NumPy, proyección a metros y búsqueda espacial con `cKDTree`: [`red.py`](rutacarmen/backend/app/motor/red.py)
   - Implementación del modelo de Tero et al. (2010): sistema de Kirchhoff disperso, estrategias `"promedio"` (LU dispersa `splu`) y `"aleatoria"` (gradiente conjugado `cg`), regla de actualización de Euler, poda de ramas muertas y reparación de conectividad: [`physarum.py`](rutacarmen/backend/app/motor/physarum.py)

2. **Indicadores, resiliencia y aprendizaje automático**
   - Métricas de longitud total, distancia media (Dijkstra), tolerancia a fallas, cobertura a `500 m`, árbol mínimo de Steiner y ajuste de rutas capturadas: [`indicadores.py`](rutacarmen/backend/app/motor/indicadores.py)
   - Simulación de cierres por zona inundada (`aristas_en_radio`), detección de aristas puente (`nx.bridges`) y cálculo de distancia a domicilio: [`fallas.py`](rutacarmen/backend/app/motor/fallas.py)
   - Recomendador de paradas mediante **k-means++ ponderado con algoritmo de Lloyd** usando población censal por esquina: [`recomendador.py`](rutacarmen/backend/app/motor/recomendador.py)

3. **Conversión de datos OSM, INEGI 2020 y migración (`E13`)**
   - Construcción del grafo simplificado de Ciudad del Carmen (`757` nodos, `1,618` tramos): [`construir_grafo.py`](rutacarmen/scripts/construir_grafo.py) y [`grafo_carmen.json`](rutacarmen/datos/grafo_carmen.json)
   - Normalización del ITER 2020 de Campeche y cálculo de pesos/población por AGEB urbana y esquina: [`normalizar_iter.py`](rutacarmen/scripts/normalizar_iter.py), [`pesos_inegi.py`](rutacarmen/scripts/pesos_inegi.py), [`iter_campeche_2020.csv`](rutacarmen/datos/iter_campeche_2020.csv), [`pesos_inegi.json`](rutacarmen/datos/pesos_inegi.json), [`poblacion_esquinas.json`](rutacarmen/datos/poblacion_esquinas.json)
   - Análisis de huecos de cobertura a `> 500 m`: [`analizar_cobertura.py`](rutacarmen/scripts/analizar_cobertura.py) y [`huecos_cobertura.json`](rutacarmen/datos/huecos_cobertura.json)
   - Migración de las 8 tablas entre bases de datos (SQLite / PostgreSQL): [`migrar_datos.py`](rutacarmen/scripts/migrar_datos.py)
   - *(Nota: `E14` Acta de validación / pruebas de aceptación figura en el registro de tareas como pendiente de anexar al repositorio).*

## Inventario de archivos (`16` archivos + `LEEME`)

- `LEEME_Alison_Cabral.txt`
- `rutacarmen/backend/app/motor/__init__.py`
- `rutacarmen/backend/app/motor/fallas.py`
- `rutacarmen/backend/app/motor/indicadores.py`
- `rutacarmen/backend/app/motor/physarum.py`
- `rutacarmen/backend/app/motor/recomendador.py`
- `rutacarmen/backend/app/motor/red.py`
- `rutacarmen/datos/grafo_carmen.json`
- `rutacarmen/datos/huecos_cobertura.json`
- `rutacarmen/datos/iter_campeche_2020.csv`
- `rutacarmen/datos/pesos_inegi.json`
- `rutacarmen/datos/poblacion_esquinas.json`
- `rutacarmen/scripts/analizar_cobertura.py`
- `rutacarmen/scripts/construir_grafo.py`
- `rutacarmen/scripts/migrar_datos.py`
- `rutacarmen/scripts/normalizar_iter.py`
- `rutacarmen/scripts/pesos_inegi.py`

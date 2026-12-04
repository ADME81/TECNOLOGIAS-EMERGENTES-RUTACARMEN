"""SS7 · Orquestación: carga de la red, ejecución de simulaciones y datos iniciales."""
# Capa intermedia entre la API (main.py) y el motor: carga datos, lanza simulaciones y guarda resultados.
from __future__ import annotations

import csv
import io
import json
import threading  # candado para que no corran dos simulaciones a la vez
import time
from functools import lru_cache  # guarda el resultado de una función para no recalcularlo

from sqlalchemy import select

from . import config
from .db import (Escenario, IndicadorEscenario, IteracionEscenario, PuntoDemanda, RutaActual, Sesion,
                 Usuario, crear_tablas)
from .motor import indicadores
from .motor.physarum import MODOS, Parametros, simular
from .motor.red import RedVial
from .seguridad import hash_clave

# Solo una simulación usa el CPU a la vez (son pesadas); las demás esperan su turno
_candado = threading.Lock()


@lru_cache
def red() -> RedVial:
    # La red vial se lee del JSON una sola vez y se reutiliza en todo el programa
    return RedVial.desde_json(config.GRAFO)


@lru_cache
def poblacion() -> list[float] | None:
    """Habitantes por esquina del grafo (Censo 2020 del INEGI), o None si el archivo no está."""
    if not config.POBLACION.is_file():
        return None
    p = json.loads(config.POBLACION.read_text(encoding="utf-8"))["poblacion"]
    # Solo se usa si tiene un valor por cada nodo (si el grafo se regeneró, ya no coincide)
    return p if len(p) == red().n else None


@lru_cache
def ciudad() -> dict | None:
    """Cifras de Ciudad del Carmen del ITER 2020 del INEGI y su cruce con la base por AGEB.

    El ITER trae una fila por localidad, así que no reparte a la gente dentro de la ciudad (eso lo hace la base
    por AGEB). Aquí se usa para dos cosas: comprobar que el total coincide y dar contexto de movilidad.
    """
    if not config.ITER.is_file():
        return None
    with open(config.ITER, encoding="utf-8") as f:
        fila = next((r for r in csv.DictReader(f) if r["CVEGEO"] == config.CVEGEO_CIUDAD), None)
    if fila is None:
        return None
    n = lambda k: int(fila[k]) if fila.get(k) else None  # celda vacía = dato reservado por el INEGI
    viv = n("TVIVPARHAB")  # viviendas particulares habitadas: base de los porcentajes de bienes
    pct = lambda k: round(100 * n(k) / viv, 1) if viv and n(k) is not None else None
    pob_ageb = round(sum(poblacion() or [])) or None  # suma de la población repartida por esquinas (base AGEB)
    return {
        "localidad": fila["NOM_LOC"], "cvegeo": fila["CVEGEO"],
        "poblacion": n("POBTOT"), "viviendas_habitadas": viv, "ocupantes_por_vivienda": float(fila["PROM_OCUP"]),
        "viviendas_con_auto": n("VPH_AUTOM"), "pct_viviendas_sin_auto": None if pct("VPH_AUTOM") is None else round(100 - pct("VPH_AUTOM"), 1),
        "pct_viviendas_con_moto": pct("VPH_MOTO"), "pct_viviendas_con_bici": pct("VPH_BICI"),
        "adultos_mayores": n("POB65_MAS"), "personas_con_discapacidad": n("PCON_DISC"),
        "validacion": {"poblacion_iter": n("POBTOT"), "poblacion_ageb": pob_ageb,
                       # la base por esquinas se redondeó a décimas, así que se admite una diferencia de hasta 10 personas
                       "coincide": pob_ageb is not None and abs(pob_ageb - n("POBTOT")) <= 10},
        "fuente": "INEGI, Censo de Población y Vivienda 2020, Principales resultados por localidad (ITER)",
    }


@lru_cache
def red_geojson() -> dict:
    # Versión ligera de la red para mandar a la interfaz y dibujarla en el mapa de Leaflet
    r = red()
    return {
        "nodos": [[round(float(a), 6), round(float(b), 6)] for a, b in zip(r.lat, r.lon)],
        # cada arista: [nodo_u, nodo_v, longitud_m, tipo, nombre]
        "aristas": [[int(a), int(b), round(float(c), 1), t, n] for a, b, c, t, n in zip(r.u, r.v, r.L, r.tipo, r.nombre)],
        "fuente": "© colaboradores de OpenStreetMap (ODbL)",
    }


def puntos_activos(s) -> list[PuntoDemanda]:
    # Puntos de demanda marcados como activos, ordenados por id
    return list(s.scalars(select(PuntoDemanda).where(PuntoDemanda.activo).order_by(PuntoDemanda.id)))


def nodos_de(puntos) -> list[int]:
    # Convierte cada punto (lat, lon) en el índice de la intersección más cercana
    r = red()
    return [r.nodo_mas_cercano(p["lat"], p["lon"]) for p in puntos]


# Caché de referencias (árbol mínimo y red completa) por conjunto de nodos: son costosas de calcular
_ref_cache: dict = {}


def referencias(nodos: list[int]) -> dict:
    clave = tuple(nodos)  # las listas no pueden ser llave de diccionario; las tuplas sí
    if clave not in _ref_cache:
        _ref_cache[clave] = indicadores.referencias(red(), nodos)
    return _ref_cache[clave]


def parametros_para(modo: str, extra: dict | None) -> Parametros:
    # Junta los parámetros del modo elegido con los que mandó el usuario (los del usuario ganan)
    base = MODOS.get(modo)
    if base is None and modo != "personalizado":
        raise ValueError("modo debe ser camiones o personalizado")
    p = Parametros(**{**(base.__dict__ if base else {}), **(extra or {})})
    p.validar()
    return p


def ejecutar_escenario(esc_id: int) -> None:
    """Corre la simulación de un escenario y guarda resultados (se llama en segundo plano)."""
    # 1) Marca el escenario como "ejecutando" y lee sus parámetros y puntos
    with Sesion() as s:
        esc = s.get(Escenario, esc_id)
        esc.estado = "ejecutando"
        s.commit()
        params = Parametros(**esc.parametros)
        puntos = esc.puntos
    t0 = time.time()
    try:
        nodos = nodos_de(puntos)
        # Si dos puntos caen en la misma intersección, se deja uno solo (con el peso del primero)
        unicos = list(dict.fromkeys(nodos))
        pesos = [next(p["peso"] for p, n in zip(puntos, nodos) if n == u) for u in unicos]
        ultimo = [0.0]  # lista para poder modificarla dentro de la función interna

        def avance(i: int, n: int) -> None:
            # Guarda el progreso en la base como máximo cada 0.5 s (para no saturarla de escrituras)
            if time.time() - ultimo[0] > 0.5:
                ultimo[0] = time.time()
                with Sesion() as s2:
                    e = s2.get(Escenario, esc_id)
                    e.avance = round(i / n, 3)
                    s2.commit()

        # 2) Corre el modelo (solo una simulación a la vez)
        with _candado:
            res = simular(red(), unicos, pesos, params, al_avanzar=avance)
        # 3) Calcula indicadores y los compara con las referencias
        ev = indicadores.evaluar(red(), res.aristas, unicos)
        norm = indicadores.normalizados(ev, referencias(unicos))
        # 4) Guarda todo en la base de datos
        with Sesion() as s:
            esc = s.get(Escenario, esc_id)
            esc.estado, esc.avance = "terminado", 1.0
            esc.iteraciones, esc.convergio, esc.reparada = res.iteraciones, res.convergio, res.reparada
            esc.nodos_demanda, esc.aristas = unicos, res.aristas
            esc.conductividad = [round(float(x), 4) for x in res.D]
            esc.convergencia = res.convergencia
            esc.segundos = round(time.time() - t0, 2)
            # Mensaje de advertencia si hubo que reparar la red o no convergió
            esc.mensaje = ("La red se reconectó tras la poda (revisar parámetros)." if res.reparada else "") + \
                          ("" if res.convergio else " No se alcanzó la tolerancia de convergencia.")
            # Fotos para la animación
            s.add_all(IteracionEscenario(escenario_id=esc_id, iteracion=h["it"], conductividad=h["D"]) for h in res.historial)
            # merge: inserta o actualiza la fila de indicadores
            s.merge(IndicadorEscenario(escenario_id=esc_id, num_aristas=ev["num_aristas"], longitud_km=ev["longitud_km"],
                                       distancia_media_km=ev["distancia_media_km"], tolerancia_fallas=ev["tolerancia_fallas"],
                                       cobertura_pct=ev["cobertura_pct"], costo_relativo=norm.get("costo_relativo"),
                                       eficiencia_relativa=norm.get("eficiencia_relativa")))
            s.commit()
    except Exception as exc:  # el error queda registrado en el escenario para mostrarlo en la interfaz
        with Sesion() as s:
            esc = s.get(Escenario, esc_id)
            esc.estado, esc.mensaje = "error", str(exc)
            s.commit()


def importar_rutas_csv(texto: str, fuente: str) -> list[str]:
    """CSV con columnas: ruta, orden, lat, lon. Devuelve los nombres importados."""
    filas = list(csv.DictReader(io.StringIO(texto)))
    # Verifica que existan las 4 columnas obligatorias
    if not filas or not {"ruta", "orden", "lat", "lon"} <= set(filas[0]):
        raise ValueError("El CSV debe tener las columnas: ruta, orden, lat, lon")
    # Agrupa las filas por nombre de ruta: {"Ruta 1": [(orden, lat, lon), ...]}
    rutas: dict[str, list] = {}
    for f in filas:
        rutas.setdefault(f["ruta"].strip(), []).append((int(f["orden"]), float(f["lat"]), float(f["lon"])))
    r = red()
    nombres = []
    with Sesion() as s:
        for nombre, pts in rutas.items():
            if len(pts) < 2:
                raise ValueError(f"La ruta '{nombre}' necesita al menos dos puntos")
            pts.sort()  # ordena por la columna "orden"
            # Valida que cada punto esté dentro del recuadro de Ciudad del Carmen
            for _, la, lo in pts:
                if not (18.55 <= la <= 18.75 and -91.95 <= lo <= -91.70):
                    raise ValueError(f"La ruta '{nombre}' tiene un punto fuera de Ciudad del Carmen ({la}, {lo})")
            latlon = [(la, lo) for _, la, lo in pts]
            # Si ya existía una ruta con ese nombre, se reemplaza
            existente = s.scalar(select(RutaActual).where(RutaActual.nombre == nombre))
            if existente:
                s.delete(existente)
                s.flush()
            s.add(RutaActual(nombre=nombre, puntos=[list(p) for p in latlon],
                             aristas=indicadores.aristas_de_ruta(r, latlon), fuente=fuente))
            nombres.append(nombre)
        s.commit()  # si algo falló antes, no se guarda nada (todo o nada)
    return nombres


def inicializar() -> None:
    """Crea tablas, usuarios iniciales, catálogo de puntos y escenarios precalculados."""
    # Se llama al arrancar el servidor. Cada paso solo se hace si la tabla correspondiente está vacía.
    crear_tablas()
    with Sesion() as s:
        # Cuentas de administrador y planeador (credenciales de config / .env)
        if not s.scalar(select(Usuario).limit(1)):
            s.add_all([
                Usuario(correo=config.ADMIN_CORREO, nombre="Administrador", clave_hash=hash_clave(config.ADMIN_CLAVE), perfil="administrador"),
                Usuario(correo=config.PLANEADOR_CORREO, nombre="Planeador municipal", clave_hash=hash_clave(config.PLANEADOR_CLAVE), perfil="planeador"),
            ])
        # Puntos de demanda desde datos/puntos_demanda.csv
        if not s.scalar(select(PuntoDemanda).limit(1)) and config.PUNTOS_CSV.exists():
            with open(config.PUNTOS_CSV, encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    s.add(PuntoDemanda(nombre=row["nombre"], tipo=row["tipo"], lat=float(row["lat"]), lon=float(row["lon"]),
                                       peso=float(row["peso"]), fuente=row["fuente_coordenadas"]))
        s.commit()
        # Escenarios precalculados (así la app muestra resultados desde el primer arranque)
        if not s.scalar(select(Escenario).limit(1)) and config.ESCENARIOS_SEMILLA.exists():
            cargar_semilla(s)


def cargar_semilla(s) -> None:
    # Carga datos/escenarios_semilla.json en las tablas de escenarios, iteraciones, indicadores y fallas
    datos = json.loads(config.ESCENARIOS_SEMILLA.read_text(encoding="utf-8"))
    for e in datos["escenarios"]:
        # Se separan las partes que van a otras tablas; lo que queda son columnas de Escenario
        hist = e.pop("historial")
        ind = e.pop("indicadores")
        fallas = e.pop("fallas", [])
        esc = Escenario(**e)
        s.add(esc)
        s.flush()  # flush asigna el id al escenario sin terminar la transacción
        s.add_all(IteracionEscenario(escenario_id=esc.id, iteracion=h["it"], conductividad=h["D"]) for h in hist)
        s.add(IndicadorEscenario(escenario_id=esc.id, **ind))
        from .db import FallaSimulada
        s.add_all(FallaSimulada(escenario_id=esc.id, **f) for f in fallas)
    s.commit()

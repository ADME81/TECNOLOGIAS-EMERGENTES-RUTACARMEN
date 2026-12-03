"""SS3 · Evaluación y comparación de redes.

Indicadores (Tero et al., 2010, más cobertura):
- TL  longitud total de la red (km)                        -> aproxima el costo de construcción
- MD  distancia media sobre la red entre pares de demanda   -> eficiencia
- FT  fracción de aristas cuya pérdida no desconecta la red -> tolerancia a fallas
- Cobertura: % de intersecciones viales de la ciudad a <= 500 m de la red
  (las intersecciones se usan como aproximación del área urbana habitada).

También se calculan dos referencias: el árbol mínimo que une los puntos (árbol de Steiner
aproximado, la red más barata posible) y la red vial completa (la más eficiente posible).
"""
from __future__ import annotations

import itertools  # pairwise: recorre una lista de dos en dos (a,b), (b,c), ...

import networkx as nx
import numpy as np
from networkx.algorithms.approximation import steiner_tree
from scipy.spatial import cKDTree

from .red import RedVial

RADIO_COBERTURA_M = 500.0  # distancia caminable a una parada (500 m)


def _dist_media_km(G: nx.Graph, demanda: list[int]) -> tuple[float, int]:
    """Distancia media (km) entre pares de demanda conectados y número de pares sin conexión."""
    ds, sin = [], 0  # ds = distancias encontradas; sin = pares que no se pueden conectar
    presentes = [t for t in demanda if t in G]
    # Cada punto que ni siquiera está en la red cuenta como desconectado de todos los demás
    sin += (len(demanda) - len(presentes)) * (len(demanda) - 1)
    for s in presentes:
        # Dijkstra desde s: distancia por la red (en metros) a todos los nodos alcanzables
        lon = nx.single_source_dijkstra_path_length(G, s, weight="L")
        for t in presentes:
            if t <= s:
                continue  # cada par se cuenta una sola vez
            if t in lon:
                ds.append(lon[t])
            else:
                sin += 1
    # Promedio en km; NaN si no hay ningún par conectado
    return (float(np.mean(ds)) / 1000.0 if ds else float("nan")), sin


def cobertura(red: RedVial, aristas, radio_m: float = RADIO_COBERTURA_M) -> float:
    # Porcentaje de intersecciones de la ciudad que quedan a radio_m o menos de algún tramo de la red
    pts = red.muestras_aristas(aristas, paso_m=50.0)  # puntos cada 50 m sobre la red
    if len(pts) == 0:
        return 0.0
    # Para cada intersección busca el punto de la red más cercano; si está más lejos que el radio, d = infinito
    d, _ = cKDTree(pts).query(red.xy, distance_upper_bound=radio_m)
    return float(np.mean(np.isfinite(d)) * 100.0)


def tolerancia_fallas(G: nx.Graph) -> float:
    # Un "puente" es una arista que, si se quita, divide la red. Tolerancia = 1 - (puentes / aristas)
    m = G.number_of_edges()
    if m == 0:
        return 0.0
    puentes = sum(1 for _ in nx.bridges(G))
    return float(1.0 - puentes / m)


def evaluar(red: RedVial, aristas, demanda: list[int]) -> dict:
    # Calcula todos los indicadores de una red (lista de aristas) y los devuelve en un diccionario
    aristas = list(aristas)
    G = red.grafo(aristas)
    md, sin = _dist_media_km(G, demanda)
    return {
        "longitud_km": round(float(red.L[aristas].sum()) / 1000.0, 2) if aristas else 0.0,
        "distancia_media_km": round(md, 3) if md == md else None,  # md == md es False solo si md es NaN
        "tolerancia_fallas": round(tolerancia_fallas(G), 3),
        "cobertura_pct": round(cobertura(red, aristas), 1),
        "pares_sin_conexion": int(sin),
        "num_aristas": len(aristas),
    }


def referencias(red: RedVial, demanda: list[int]) -> dict:
    """Árbol mínimo (Steiner aproximado) y red completa, para normalizar los indicadores."""
    Gfull = red.grafo()
    # Árbol de Steiner: la red más corta que une todos los puntos de demanda (método de Mehlhorn, aproximado)
    arbol = steiner_tree(Gfull, demanda, weight="L", method="mehlhorn")
    aristas_arbol = sorted(int(d["e"]) for _, _, d in arbol.edges(data=True))
    return {
        "arbol_minimo": {"aristas": aristas_arbol, **evaluar(red, aristas_arbol, demanda)},
        "red_completa": evaluar(red, range(red.m), demanda),  # todas las calles
    }


def normalizados(ind: dict, ref: dict) -> dict:
    """TL relativo al árbol mínimo y MD relativo a la red completa (como en Tero et al.)."""
    a, c = ref["arbol_minimo"], ref["red_completa"]
    out = {}
    # costo_relativo = 1.5 significa que la red mide 50 % más que el árbol mínimo
    if a["longitud_km"]:
        out["costo_relativo"] = round(ind["longitud_km"] / a["longitud_km"], 2)
    # eficiencia_relativa cercana a 1 = los viajes son casi tan cortos como usando todas las calles
    if ind.get("distancia_media_km") and c.get("distancia_media_km"):
        out["eficiencia_relativa"] = round(ind["distancia_media_km"] / c["distancia_media_km"], 2)
    return out


def aristas_de_ruta(red: RedVial, puntos_latlon: list[tuple[float, float]]) -> list[int]:
    """Convierte una ruta capturada como secuencia de puntos en aristas del grafo
    (cada punto se ajusta al nodo más cercano y se une con el camino más corto)."""
    G = red.grafo()
    nodos = [red.nodo_mas_cercano(lat, lon) for lat, lon in puntos_latlon]
    # Quita nodos repetidos consecutivos (dos puntos de la ruta que cayeron en la misma esquina)
    nodos = [n for i, n in enumerate(nodos) if i == 0 or n != nodos[i - 1]]
    aristas: set[int] = set()
    # Une cada par de nodos consecutivos con el camino más corto y junta las aristas usadas
    for a, b in itertools.pairwise(nodos):
        camino = nx.shortest_path(G, a, b, weight="L")
        for x, y in itertools.pairwise(camino):
            aristas.add(int(G[x][y]["e"]))
    return sorted(aristas)

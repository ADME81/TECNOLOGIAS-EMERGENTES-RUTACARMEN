"""SS4 · Simulación de fallas y resiliencia (por ejemplo, calles inundadas)."""
from __future__ import annotations

import networkx as nx
import numpy as np

from .indicadores import _dist_media_km, cobertura
from .red import RedVial


def aristas_en_radio(red: RedVial, aristas, lat: float, lon: float, radio_m: float) -> list[int]:
    """Aristas de la red cuyo trazo pasa a menos de ``radio_m`` del punto (zona inundada)."""
    c = red.a_xy(lat, lon)  # centro de la zona inundada, en metros
    fuera = []
    for e in aristas:
        p, q = red.xy[red.u[e]], red.xy[red.v[e]]  # extremos del tramo
        d = q - p
        # Proyección del centro sobre el segmento p-q: t entre 0 y 1 da el punto más cercano del tramo
        t = 0.0 if not d.any() else float(np.clip(np.dot(c - p, d) / np.dot(d, d), 0, 1))
        # Si ese punto más cercano está dentro del radio, el tramo queda cerrado
        if np.linalg.norm(p + t * d - c) <= radio_m:
            fuera.append(int(e))
    return fuera


def aristas_criticas(red: RedVial, aristas) -> list[int]:
    """Aristas puente: si cualquiera falla, la red se divide (puntos únicos de falla)."""
    G = red.grafo(aristas)
    return sorted(int(G[a][b]["e"]) for a, b in nx.bridges(G))


def simular_falla(red: RedVial, aristas, demanda: list[int], cerradas) -> dict:
    # Compara la red antes (G0) y después (G1) de cerrar las aristas indicadas
    aristas = list(aristas)
    cerradas = set(int(e) for e in cerradas) & set(aristas)  # solo cuentan las que sí son de la red
    restantes = [e for e in aristas if e not in cerradas]
    G0 = red.grafo(aristas)
    G1 = red.grafo(restantes)
    # Los puntos que se quedaron sin calles siguen existiendo como nodos aislados
    for t in demanda:
        G1.add_node(t)
    md0, _ = _dist_media_km(G0, demanda)
    md1, sin = _dist_media_km(G1, demanda)
    # componente que conserva más puntos de demanda; los demás quedan desconectados
    comp = max(nx.connected_components(G1), key=lambda c: sum(t in c for t in demanda))
    desconectados = [t for t in demanda if t not in comp]
    # la cobertura después de la falla solo cuenta la parte de la red que sigue unida a la mayoría
    utiles = [e for e in restantes if red.u[e] in comp]
    cob0, cob1 = cobertura(red, aristas), cobertura(red, utiles)
    return {
        "aristas_cerradas": sorted(cerradas),
        "puntos_desconectados": len(desconectados),
        "nodos_desconectados": desconectados,
        "pares_sin_conexion": int(sin),
        "distancia_media_antes_km": round(md0, 3) if md0 == md0 else None,
        "distancia_media_despues_km": round(md1, 3) if md1 == md1 else None,
        # el aumento solo tiene sentido si todos los pares siguen conectados
        "aumento_distancia_pct": round((md1 / md0 - 1) * 100, 1) if sin == 0 and md0 == md0 and md1 == md1 and md0 else None,
        "cobertura_perdida_pct": round(cob0 - cob1, 1),
        "aristas_criticas": aristas_criticas(red, restantes),  # nuevos puntos débiles tras la falla
    }


def distancia_a_red(red: RedVial, aristas, lat: float, lon: float) -> dict:
    """Distancia (m) de un punto cualquiera al tramo más cercano de la red propuesta."""
    # Se usa cuando el usuario da clic en el mapa (HU10: ¿qué tan lejos me queda la red?)
    from scipy.spatial import cKDTree
    pts = red.muestras_aristas(list(aristas), paso_m=10.0)  # muestras finas, cada 10 m
    d, i = cKDTree(pts).query(red.a_xy(lat, lon))
    return {"distancia_m": round(float(d), 1), "dentro_de_500m": bool(d <= 500.0)}

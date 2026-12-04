"""IA · Recomendador de nuevas paradas (aprendizaje automático no supervisado).

Problema: la red propuesta deja esquinas a más de 500 m de cualquier tramo. ¿Dónde conviene agregar
un punto de demanda para cubrir a más gente?

Método: k-means ponderado (algoritmo de Lloyd con arranque k-means++).
1. Se calculan las esquinas sin cobertura: distancia a la red mayor que ``radio_m``.
2. Cada esquina pesa lo que su población según el Censo 2020 del INEGI (datos/poblacion_esquinas.json).
3. k-means agrupa esas esquinas en ``k`` zonas minimizando  Σ w_i · ||x_i − c_j||²,
   es decir, pone cada centro donde se concentra la gente sin servicio.
4. Cada centro se mueve a la esquina real más cercana (así la propuesta cae sobre una calle) y se estima
   cuántas personas quedarían a ``radio_m`` o menos de ella.

Todo corre con NumPy y SciPy, sin internet ni servicios externos.
"""
from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree

from .red import RedVial


def esquinas_sin_cobertura(red: RedVial, aristas, radio_m: float = 500.0) -> np.ndarray:
    # Índices de las intersecciones que están a más de radio_m de la red
    pts = red.muestras_aristas(aristas, paso_m=50.0)
    if len(pts) == 0:
        return np.arange(red.n)  # sin red, ninguna esquina está cubierta
    d, _ = cKDTree(pts).query(red.xy, distance_upper_bound=radio_m)
    return np.flatnonzero(~np.isfinite(d))  # d infinito = ningún punto de la red dentro del radio


def kmeans_ponderado(X: np.ndarray, w: np.ndarray, k: int, semilla: int = 7, max_iter: int = 100):
    """Lloyd con arranque k-means++ ponderado. Devuelve (centros, etiquetas, inercia, iteraciones)."""
    rng = np.random.default_rng(semilla)
    n = len(X)
    k = max(1, min(k, n))  # no puede haber más grupos que puntos
    # --- Arranque k-means++: el primer centro se elige al azar según la población ---
    centros = [X[rng.choice(n, p=w / w.sum())]]
    for _ in range(1, k):
        # Distancia al cuadrado de cada punto a su centro más cercano
        d2 = np.min(((X[:, None, :] - np.array(centros)[None]) ** 2).sum(-1), axis=1)
        # Probabilidad proporcional a población × distancia²: favorece zonas pobladas y lejanas
        p = w * d2
        centros.append(X[rng.choice(n, p=p / p.sum())] if p.sum() > 0 else X[rng.integers(n)])
    C = np.array(centros, float)
    etiquetas = np.zeros(n, int)
    # --- Algoritmo de Lloyd: asignar y recalcular hasta que nada cambie ---
    for it in range(1, max_iter + 1):
        d2 = ((X[:, None, :] - C[None]) ** 2).sum(-1)  # matriz (n, k) de distancias²
        nuevas = d2.argmin(1)  # cada punto va al centro más cercano
        for j in range(k):
            m = nuevas == j
            if m.any() and w[m].sum() > 0:
                # Nuevo centro = promedio ponderado por población de sus miembros
                C[j] = (w[m, None] * X[m]).sum(0) / w[m].sum()
        if it > 1 and np.array_equal(nuevas, etiquetas):
            etiquetas = nuevas
            break  # convergió: ninguna esquina cambió de grupo
        etiquetas = nuevas
    # Inercia: suma ponderada de distancias² a su centro (qué tan compactos son los grupos)
    inercia = float((w * ((X - C[etiquetas]) ** 2).sum(1)).sum())
    return C, etiquetas, inercia, it


def recomendar(red: RedVial, aristas, poblacion=None, k: int = 5, radio_m: float = 500.0, semilla: int = 7) -> dict:
    # Si no hay datos de población, todas las esquinas pesan lo mismo
    pob = np.ones(red.n) if poblacion is None else np.asarray(poblacion, float)
    total = float(pob.sum())
    sin = esquinas_sin_cobertura(red, aristas, radio_m)
    # Datos generales que se devuelven siempre
    base = {"k": k, "radio_m": radio_m, "esquinas_sin_cobertura": int(len(sin)),
            "poblacion_total": round(total), "poblacion_sin_cobertura": round(float(pob[sin].sum())),
            "cobertura_poblacion_pct": round(float(100 * (1 - pob[sin].sum() / total)), 1) if total else None}
    if len(sin) == 0:
        # Todo está cubierto: no hay nada que recomendar
        return {**base, "metodo": "k-means ponderado por población", "sugerencias": [], "inercia": 0.0, "iteraciones": 0}
    X = red.xy[sin]  # coordenadas de las esquinas sin cobertura
    w = pob[sin] + 1e-6           # una esquina sin habitantes registrados todavía cuenta un poco
    C, et, inercia, it = kmeans_ponderado(X, w, k, semilla)
    arbol = cKDTree(X)
    sug = []
    for j, c in enumerate(C):
        miembros = sin[et == j]  # esquinas del grupo j
        if len(miembros) == 0:
            continue
        # La parada sugerida es la esquina real del grupo más cercana a su centro
        nodo = int(miembros[np.argmin(((red.xy[miembros] - c) ** 2).sum(1))])
        # Esquinas sin cobertura que quedarían a radio_m o menos de esa parada
        cerca = sin[arbol.query_ball_point(red.xy[nodo], radio_m)]
        sug.append({"nodo": nodo, "lat": round(float(red.lat[nodo]), 6), "lon": round(float(red.lon[nodo]), 6),
                    # nombre de la primera calle con nombre que toca ese nodo
                    "calle": next((red.nombre[e] for e in np.flatnonzero((red.u == nodo) | (red.v == nodo)) if red.nombre[e]), ""),
                    "esquinas_zona": int(len(miembros)), "poblacion_zona": round(float(pob[miembros].sum())),
                    "poblacion_que_cubriria": round(float(pob[cerca].sum()))})
    # Ordena de la sugerencia que más gente cubriría a la que menos
    sug.sort(key=lambda s: -s["poblacion_que_cubriria"])
    for i, s in enumerate(sug, 1):
        s["orden"] = i
    return {**base, "metodo": "k-means ponderado por población", "sugerencias": sug,
            "inercia": round(inercia / 1e6, 3), "iteraciones": it}  # inercia en km² (m² / 1e6)

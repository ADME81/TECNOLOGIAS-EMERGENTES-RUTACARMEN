"""SS1 · Representación de la red vial como grafo de tubos.

La red se carga desde ``datos/grafo_carmen.json`` (generado por scripts/construir_grafo.py)
y se guarda en arreglos NumPy para que el motor de simulación trabaje sin objetos de Python
en el ciclo principal.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from functools import cached_property  # calcula una propiedad una sola vez y la guarda
from pathlib import Path

import networkx as nx  # grafos: caminos más cortos, componentes conexas
import numpy as np  # arreglos numéricos rápidos
from scipy.spatial import cKDTree  # árbol k-d para buscar el punto más cercano rápidamente

R_TIERRA_M = 6_371_000.0  # radio medio de la Tierra en metros


@dataclass
class RedVial:
    # Nodos = intersecciones; aristas = tramos de calle. n = número de nodos, m = número de aristas.
    lat: np.ndarray            # (n,)
    lon: np.ndarray            # (n,)
    u: np.ndarray              # (m,) nodo origen de cada arista
    v: np.ndarray              # (m,) nodo destino de cada arista
    L: np.ndarray              # (m,) longitud en metros
    tipo: list[str] = field(default_factory=list)  # tipo de vía en OSM (primary, residential...)
    nombre: list[str] = field(default_factory=list)  # nombre de la calle

    # ------------------------------------------------------------------ carga
    @classmethod
    def desde_json(cls, ruta: str | Path) -> "RedVial":
        # Lee el archivo JSON y delega la construcción a desde_dict
        d = json.loads(Path(ruta).read_text(encoding="utf-8"))
        return cls.desde_dict(d)

    @classmethod
    def desde_dict(cls, d: dict) -> "RedVial":
        # Ordena los nodos por id y verifica que vayan de 0 a n-1 (se usan como índices de arreglo)
        nodos = sorted(d["nodos"], key=lambda n: n["id"])
        if [n["id"] for n in nodos] != list(range(len(nodos))):
            raise ValueError("Los nodos deben estar numerados de 0 a n-1")
        ar = d["aristas"]
        # Convierte las listas de diccionarios en arreglos NumPy (una columna por atributo)
        return cls(
            lat=np.array([n["lat"] for n in nodos], float),
            lon=np.array([n["lon"] for n in nodos], float),
            u=np.array([a["u"] for a in ar], int),
            v=np.array([a["v"] for a in ar], int),
            L=np.array([max(float(a["L"]), 1.0) for a in ar], float),  # mínimo 1 m para no dividir entre 0
            tipo=[a.get("tipo", "") for a in ar],
            nombre=[a.get("nombre", "") for a in ar],
        )

    # ------------------------------------------------------------- propiedades
    @property
    def n(self) -> int:
        # Número de nodos (intersecciones)
        return len(self.lat)

    @property
    def m(self) -> int:
        # Número de aristas (tramos)
        return len(self.L)

    @cached_property
    def xy(self) -> np.ndarray:
        """Coordenadas planas en metros (proyección equirectangular local)."""
        # Para una zona pequeña como la isla, basta con escalar la longitud por cos(latitud media)
        lat0 = math.radians(float(self.lat.mean()))
        x = np.radians(self.lon) * R_TIERRA_M * math.cos(lat0)
        y = np.radians(self.lat) * R_TIERRA_M
        return np.column_stack([x, y])  # matriz (n, 2)

    @cached_property
    def _arbol_nodos(self) -> cKDTree:
        # Índice espacial de los nodos; se construye una vez y se reutiliza
        return cKDTree(self.xy)

    def a_xy(self, lat: float, lon: float) -> np.ndarray:
        # Convierte un solo punto (lat, lon) a metros con la misma proyección que xy
        lat0 = math.radians(float(self.lat.mean()))
        return np.array([math.radians(lon) * R_TIERRA_M * math.cos(lat0), math.radians(lat) * R_TIERRA_M])

    def nodo_mas_cercano(self, lat: float, lon: float) -> int:
        # Devuelve el índice de la intersección más cercana a una coordenada (ej. un punto de demanda)
        _, i = self._arbol_nodos.query(self.a_xy(lat, lon))
        return int(i)

    def grafo(self, aristas: np.ndarray | list[int] | None = None) -> nx.Graph:
        """Grafo NetworkX con el atributo ``L`` (m) y el índice de arista ``e``."""
        # Si no se pasan aristas se construye la red vial completa; si se pasan, solo ese subconjunto
        G = nx.Graph()
        idx = range(self.m) if aristas is None else aristas
        for e in idx:
            a, b = int(self.u[e]), int(self.v[e])
            G.add_edge(a, b, L=float(self.L[e]), e=int(e))  # "e" permite volver al índice original
        return G

    def muestras_aristas(self, aristas, paso_m: float = 50.0) -> np.ndarray:
        """Puntos (x, y) cada ``paso_m`` metros sobre las aristas indicadas."""
        # Se usa para medir distancias a la red: en vez de solo los nodos, se toman puntos a lo largo de cada calle
        pts = []
        for e in aristas:
            p, q = self.xy[self.u[e]], self.xy[self.v[e]]  # extremos del tramo
            k = max(1, int(np.linalg.norm(q - p) // paso_m))  # cuántos segmentos caben
            t = np.linspace(0, 1, k + 1)[:, None]  # fracciones 0, 1/k, ..., 1
            pts.append(p + t * (q - p))  # interpolación lineal entre p y q
        return np.vstack(pts) if pts else np.empty((0, 2))

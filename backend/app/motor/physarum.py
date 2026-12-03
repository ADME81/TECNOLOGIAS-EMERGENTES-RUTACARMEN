"""SS2 · Motor de simulación Physarum (Tero et al., 2010, Science 327:439-442).

Cada arista (i, j) es un tubo de longitud L y conductividad D. En cada iteración:

1. Cada punto de demanda k actúa como fuente que inyecta I0; los demás puntos son sumideros
   que reciben ese flujo en proporción a su peso.
2. Se resuelve el sistema de Kirchhoff  sum_j (D_ij / L_ij)(p_i - p_j) = b_i  para las
   presiones p (matriz laplaciana dispersa).
3. Se calcula el flujo  Q_ij = (D_ij / L_ij)(p_i - p_j).
4. Se actualiza la conductividad con Euler:  D <- D + dt (f(|Q|) - D),  f(Q) = Q^mu / (1 + Q^mu).

Estrategias:
- "promedio" (predeterminada): en cada iteración se resuelven las K fuentes con una sola
  factorización LU (K lados derechos) y f(|Q|) se promedia con los pesos de los puntos. Es
  determinista y converge de forma estable.
- "aleatoria": como en el artículo original, una fuente elegida al azar por iteración; el
  sistema se resuelve con gradiente conjugado precondicionado (Jacobi), con respaldo LU.

Al terminar, las aristas con D menor que el umbral se podan y se eliminan las ramas que no
conducen a ningún punto de demanda.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Callable

import networkx as nx
import numpy as np
import scipy.sparse as sp  # matrices dispersas (casi todos sus elementos son 0)
from scipy.sparse.linalg import cg, splu  # cg = gradiente conjugado; splu = factorización LU dispersa

from .red import RedVial

D_MIN = 1e-6  # evita que la laplaciana se vuelva singular cuando un tubo desaparece


@dataclass
class Parametros:
    # Parámetros del modelo; los valores por defecto sirven para el modo personalizado
    mu: float = 1.8              # exponente de la respuesta de los tubos (competencia)
    I0: float = 2.0              # flujo total que entra por la fuente
    iteraciones: int = 400       # máximo de iteraciones
    dt: float = 0.25             # paso de tiempo de Euler
    umbral: float = 0.05         # conductividad mínima para conservar un tubo (relativa a max D)
    semilla: int = 42            # reproducibilidad
    guardar_cada: int = 2        # cada cuántas iteraciones se guarda el estado para la animación
    tolerancia: float = 1e-3     # cambio máximo de D por iteración para declarar convergencia
    ventana: int = 30            # (estrategia aleatoria) iteraciones para medir estabilidad
    escala_km: bool = True       # longitudes en km dentro del sistema (mejor condicionamiento)
    estrategia: str = "promedio" # "promedio" o "aleatoria"

    def validar(self) -> None:
        # Lista de (condición, mensaje). Si una condición falla se lanza ValueError con su mensaje,
        # que la API convierte en un error 400 para el usuario.
        reglas = [
            (0.5 <= self.mu <= 4.0, "mu debe estar entre 0.5 y 4"),
            (0.05 <= self.I0 <= 50, "I0 debe estar entre 0.05 y 50"),
            (10 <= self.iteraciones <= 3000, "iteraciones debe estar entre 10 y 3000"),
            (0.01 <= self.dt <= 1.0, "dt debe estar entre 0.01 y 1"),
            (0.0 < self.umbral < 1.0, "umbral debe estar entre 0 y 1"),
            (1 <= self.guardar_cada <= 100, "guardar_cada debe estar entre 1 y 100"),
            (self.estrategia in ("promedio", "aleatoria"), "estrategia debe ser 'promedio' o 'aleatoria'"),
        ]
        for ok, msg in reglas:
            if not ok:
                raise ValueError(msg)


# Configuraciones predefinidas que el usuario puede elegir por nombre
MODOS = {
    # Red de camión urbano (propuesta): caminos alternos ante fallas; competencia débil, flujo alto.
    "camiones": Parametros(mu=1.5, I0=3.0),
}


@dataclass
class Resultado:
    # Lo que devuelve simular(); servicios.py lo guarda en la tabla escenarios
    D: np.ndarray                       # conductividad final por arista
    aristas: list[int]                  # aristas de la red propuesta (podada)
    historial: list[dict]               # [{"it": k, "D": [...]}] para la animación
    convergencia: list[float]           # km de red activa por iteración
    iteraciones: int
    convergio: bool
    reparada: bool                      # True si hubo que reconectar puntos tras la poda
    nodos_demanda: list[int]
    parametros: dict = field(default_factory=dict)


def _laplaciana(red: RedVial, g: np.ndarray) -> sp.csr_matrix:
    # Construye la matriz laplaciana ponderada: A[i,i] = suma de conductancias que tocan i,
    # A[i,j] = -conductancia del tubo i-j. g = D / L de cada arista.
    n = red.n
    # Cada arista aporta 4 valores: (u,v) y (v,u) negativos, (u,u) y (v,v) positivos
    filas = np.concatenate([red.u, red.v, red.u, red.v])
    cols = np.concatenate([red.v, red.u, red.u, red.v])
    vals = np.concatenate([-g, -g, g, g])
    # csr_matrix suma automáticamente los valores repetidos en la misma posición
    return sp.csr_matrix((vals, (filas, cols)), shape=(n, n))


def resolver_presiones(A: sp.csr_matrix, b: np.ndarray, tierra: int, x0: np.ndarray | None = None) -> np.ndarray:
    """Resuelve A p = b fijando p[tierra] = 0 (la laplaciana es singular sin esa condición)."""
    n = A.shape[0]
    # Quita la fila y la columna del nodo "tierra" (presión de referencia = 0)
    mask = np.ones(n, bool)
    mask[tierra] = False
    Ar = A[mask][:, mask].tocsc()
    br = b[mask]
    # Precondicionador de Jacobi: la inversa de la diagonal (acelera el gradiente conjugado)
    diag = Ar.diagonal()
    M = sp.diags(1.0 / np.where(diag > 0, diag, 1.0))
    # x0 = solución anterior como punto de partida (arranque en caliente)
    x, info = cg(Ar, br, x0=None if x0 is None else x0[mask], rtol=1e-8, maxiter=4 * n, M=M)
    # Si el gradiente conjugado no converge o da valores inválidos, se usa el método directo (LU)
    if info != 0 or not np.all(np.isfinite(x)):
        x = splu(Ar).solve(br)
    # Reinserta la presión 0 del nodo tierra
    p = np.zeros(n)
    p[mask] = x
    return p


def _poda(red: RedVial, D: np.ndarray, demanda: list[int], umbral: float) -> tuple[list[int], bool]:
    # Se quedan solo los tubos con conductividad >= umbral * (conductividad máxima)
    activas = np.flatnonzero(D >= umbral * D.max())
    G = red.grafo(activas)
    # Asegura que todos los puntos de demanda estén en el grafo aunque se hayan quedado sin tubos
    for t in demanda:
        G.add_node(t)
    reparada = False
    # Reconectar componentes que contengan puntos de demanda (riesgo R01: red desconectada)
    comps = [c for c in nx.connected_components(G) if any(t in c for t in demanda)]
    if len(comps) > 1:
        reparada = True
        Gfull = red.grafo()
        # Peso para el camino de reparación: preferir tubos cortos y gruesos (L / D pequeño)
        peso = {e: red.L[e] / max(D[e], D_MIN) for e in range(red.m)}
        for a, b, d in Gfull.edges(data=True):
            d["w"] = peso[d["e"]]
        base = comps[0]
        # Une cada componente suelta con la base mediante el camino más barato
        for c in comps[1:]:
            s = next(t for t in demanda if t in base)  # un punto de demanda de la base
            r = next(t for t in demanda if t in c)  # un punto de demanda de la componente suelta
            camino = nx.shortest_path(Gfull, s, r, weight="w")
            for a, b in zip(camino[:-1], camino[1:]):
                G.add_edge(a, b, **Gfull[a][b])
            base = base | c | set(camino)  # la base crece con la componente y el camino agregados
    # quitar componentes sin demanda y ramas colgantes que no llevan a ningún punto
    G = G.subgraph(max((c for c in nx.connected_components(G) if any(t in c for t in demanda)), key=len)).copy()
    terminales = set(demanda)
    # Hojas = nodos con 0 o 1 conexión que no son puntos de demanda; se quitan repetidamente
    hojas = [x for x in G.nodes if G.degree(x) <= 1 and x not in terminales]
    while hojas:
        G.remove_nodes_from(hojas)
        hojas = [x for x in G.nodes if G.degree(x) <= 1 and x not in terminales]
    # Devuelve los índices de las aristas que sobrevivieron, ordenados
    return sorted(int(d["e"]) for _, _, d in G.edges(data=True)), reparada


def simular(red: RedVial, demanda: list[int], pesos: list[float] | None = None,
            params: Parametros | None = None,
            al_avanzar: Callable[[int, int], None] | None = None) -> Resultado:
    """Ejecuta el modelo sobre ``red`` con los nodos de ``demanda`` como fuentes de alimento."""
    # --- Preparación y validación de la entrada ---
    params = params or Parametros()
    params.validar()
    demanda = list(dict.fromkeys(int(t) for t in demanda))  # quita nodos repetidos conservando el orden
    if len(demanda) < 2:
        raise ValueError("Se necesitan al menos dos puntos de demanda distintos")
    w = np.ones(len(demanda)) if pesos is None else np.asarray(pesos, float)[: len(demanda)]
    if np.any(w <= 0):
        raise ValueError("Los pesos deben ser positivos")
    prob = w / w.sum()  # pesos normalizados (suman 1)
    rng = np.random.default_rng(params.semilla)  # generador aleatorio con semilla fija

    Lk = red.L / 1000.0 if params.escala_km else red.L  # longitudes en km
    D = np.ones(red.m)  # todos los tubos empiezan con conductividad 1
    p_prev = None  # presiones de la iteración anterior (arranque en caliente del CG)
    historial = [{"it": 0, "D": np.round(D, 3).tolist()}]
    convergencia: list[float] = []
    convergio = False
    K = len(demanda)
    # Lados derechos: columna k = fuente en el punto k, sumideros en los demás según su peso
    Bfull = np.zeros((red.n, K))
    for k in range(K):
        otros = [i for i in range(K) if i != k]
        cuota = w[otros] / w[otros].sum()  # qué parte del flujo recibe cada sumidero
        Bfull[demanda[k], k] = params.I0  # entra I0 en la fuente
        for i, c in zip(otros, cuota):
            Bfull[demanda[i], k] -= params.I0 * c  # sale en los sumideros (la suma total es 0)
    tierra = demanda[0]  # nodo de referencia con presión 0
    mask = np.ones(red.n, bool)
    mask[tierra] = False
    it = 0
    # --- Ciclo principal del modelo ---
    for it in range(1, params.iteraciones + 1):
        g = D / Lk  # conductancia de cada tubo
        A = _laplaciana(red, g)
        if params.estrategia == "promedio":
            # Una sola factorización LU resuelve las K fuentes a la vez (K columnas)
            Ar = A[mask][:, mask].tocsc()
            P = np.zeros((red.n, K))
            P[mask] = splu(Ar).solve(Bfull[mask])
            Q = g[:, None] * (P[red.u] - P[red.v])           # (m, K)
            aQ = np.abs(Q) ** params.mu
            F = (aQ / (1.0 + aQ)) @ prob  # f(|Q|) promediada con los pesos de las fuentes
        else:
            # Estrategia del artículo: una sola fuente al azar (según su peso) en cada iteración
            k = rng.choice(K, p=prob)
            p = resolver_presiones(A, Bfull[:, k], demanda[(k + 1) % K], p_prev)
            p_prev = p
            aQ = np.abs(g * (p[red.u] - p[red.v])) ** params.mu
            F = aQ / (1.0 + aQ)
        # Paso de Euler: los tubos con mucho flujo crecen y los demás se adelgazan (sin bajar de D_MIN)
        D_nuevo = np.maximum(D + params.dt * (F - D), D_MIN)
        cambio = float(np.max(np.abs(D_nuevo - D)))  # el mayor cambio de esta iteración
        D = D_nuevo

        # Kilómetros de red "viva" (por encima del umbral), para la gráfica de convergencia
        activa_km = float(red.L[D >= params.umbral * D.max()].sum() / 1000.0)
        convergencia.append(round(activa_km, 3))
        if it % params.guardar_cada == 0:
            historial.append({"it": it, "D": np.round(D, 3).tolist()})  # foto para la animación
        if al_avanzar:
            al_avanzar(it, params.iteraciones)  # avisa el progreso (actualiza la barra en la interfaz)
        # --- Criterios de paro ---
        if params.estrategia == "promedio":
            # Converge cuando ninguna conductividad cambia más que la tolerancia (tras 20 iteraciones mínimo)
            if it >= 20 and cambio < params.tolerancia:
                convergio = True
                break
        elif it >= max(60, params.ventana):
            # En la aleatoria D oscila; se considera estable si los km activos varían menos del 1 % en la ventana
            v = convergencia[-params.ventana:]
            if (max(v) - min(v)) <= 0.01 * max(np.mean(v), 1e-9):
                convergio = True
                break
    # Guarda siempre el estado final en el historial
    if historial[-1]["it"] != it:
        historial.append({"it": it, "D": np.round(D, 3).tolist()})
    aristas, reparada = _poda(red, D, demanda, params.umbral)
    return Resultado(D=D, aristas=aristas, historial=historial, convergencia=convergencia,
                     iteraciones=it, convergio=convergio, reparada=reparada,
                     nodos_demanda=demanda, parametros=asdict(params))

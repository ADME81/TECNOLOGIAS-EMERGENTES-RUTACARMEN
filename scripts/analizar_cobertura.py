"""Análisis de cobertura: qué intersecciones quedan a más de 500 m de la red propuesta y qué pasa si se
agregan puntos de demanda en esos huecos. Todo se calcula en memoria; no toca la base de datos.

Uso (desde la carpeta backend):  python ../scripts/analizar_cobertura.py
"""
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial import cKDTree

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))
from app.motor.indicadores import RADIO_COBERTURA_M, cobertura, evaluar  # noqa: E402
from app.motor.physarum import MODOS, Parametros, simular  # noqa: E402
from app.motor.red import RedVial  # noqa: E402

red = RedVial.desde_json(RAIZ / "datos/grafo_carmen.json")
g = json.loads((RAIZ / "datos/grafo_carmen.json").read_text(encoding="utf-8"))
nombre_arista = [a.get("nombre") or "" for a in g["aristas"]]
puntos = [r for r in csv.DictReader(open(RAIZ / "datos/puntos_demanda.csv", encoding="utf-8"))]
demanda = [red.nodo_mas_cercano(float(p["lat"]), float(p["lon"])) for p in puntos]
pesos = [float(p["peso"]) for p in puntos]


def correr(dem, pes, params):
    r = simular(red, dem, pes, params)
    ind = evaluar(red, r.aristas, list(dict.fromkeys(dem)))
    return r, ind


def distancias_a_red(aristas):
    pts = red.muestras_aristas(aristas, paso_m=50.0)
    d, _ = cKDTree(pts).query(red.xy)
    return d


def calle_cercana(i):
    """Nombre de la calle con nombre más cercana al nodo i."""
    mejor, dm = "", 1e18
    for e, nm in enumerate(nombre_arista):
        if not nm:
            continue
        p, q = red.xy[red.u[e]], red.xy[red.v[e]]
        c = (p + q) / 2
        d = float(np.hypot(*(c - red.xy[i])))
        if d < dm:
            dm, mejor = d, nm
    return mejor


def punto_cercano(i):
    d = [math.hypot(*(red.a_xy(float(p["lat"]), float(p["lon"])) - red.xy[i])) for p in puntos]
    k = int(np.argmin(d))
    return puntos[k]["nombre"], d[k]


resultados = {}
for modo in ("camiones",):
    r, ind = correr(demanda, pesos, Parametros(**{**MODOS[modo].__dict__}))
    resultados[modo] = (r, ind)
    d = distancias_a_red(r.aristas)
    print(f"{modo:12s} cobertura {ind['cobertura_pct']:5.1f} %  fuera de {RADIO_COBERTURA_M:.0f} m: {int((d > RADIO_COBERTURA_M).sum())} de {len(d)}")

# Huecos de la red de camiones, agrupados por proximidad (enlace simple a 600 m)
r_cam, ind_cam = resultados["camiones"]
d = distancias_a_red(r_cam.aristas)
fuera = np.where(d > RADIO_COBERTURA_M)[0]
grupos = fcluster(linkage(red.xy[fuera], method="single"), t=600, criterion="distance")
tabla = []
for gid in np.unique(grupos):
    idx = fuera[grupos == gid]
    c = red.xy[idx].mean(axis=0)
    # candidato: la intersección del grupo que deja a 500 m el mayor número de intersecciones del grupo
    vec = np.hypot(*(red.xy[idx][:, None, :] - red.xy[idx][None, :, :]).transpose(2, 0, 1))
    cubre = (vec <= RADIO_COBERTURA_M).sum(axis=1) - 1e-6 * np.hypot(*(red.xy[idx] - c).T)
    cand = int(idx[np.argmax(cubre)])
    pn, pd = punto_cercano(cand)
    tabla.append(dict(n=len(idx), lat=float(red.lat[idx].mean()), lon=float(red.lon[idx].mean()), calle=calle_cercana(cand),
                      punto=pn, punto_m=pd, dmed=float(d[idx].mean()), dmax=float(d[idx].max()), nodo=cand))
tabla.sort(key=lambda t: -t["n"])
print("\nZonas sin cobertura (red de camiones)")
print(f"{'#':>2} {'int.':>4} {'centro':>20} {'calle más cercana':32} {'punto de demanda más cercano':30} {'d media':>8} {'d máx':>7} {'nodo':>5}")
for k, t in enumerate(tabla, 1):
    print(f"{k:>2} {t['n']:>4} {t['lat']:9.4f},{t['lon']:9.4f} {t['calle'][:32]:32} {t['punto'][:22]+' ('+str(round(t['punto_m']))+' m)':30} "
          f"{t['dmed']:7.0f}m {t['dmax']:6.0f}m {t['nodo']:>5}")
json.dump(tabla, open(RAIZ / "datos/huecos_cobertura.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# Simulaciones con puntos nuevos (en memoria)
# Ubicación propuesta para cada hueco. Se probó también el nodo automático de cada grupo, pero en el hueco
# poniente (46 intersecciones repartidas en 1.7 km) un punto más al poniente cubre mucho más.
PROPUESTOS = [
    ("Poniente · Héroes del 21 de Abril", 18.6496, -91.8500), ("Norte · Malecón Costero (San Agustín)", 18.6641, -91.8257),
    ("Oriente · Abasolo / Santo Domingo", 18.6385, -91.7740), ("Sur · Calle Pescador (Manigua)", 18.6284, -91.8253),
    ("Sur · Calle Flamingo", 18.6362, -91.8049), ("Nororiente · Palo de Tinte", 18.6695, -91.7771),
    ("Nororiente · Privada Caracoles", 18.6710, -91.7678), ("Arco Iris", 18.6585, -91.7901), ("Avenida Edzná", 18.6503, -91.7653),
]
nodos_prop = [red.nodo_mas_cercano(la, lo) for _, la, lo in PROPUESTOS]
top5, top9 = nodos_prop[:5], nodos_prop
print("\nPuntos propuestos (se omite el acceso de la carretera a Villahermosa, a 3.5 km de la red)")
for (nm, la, lo), n in zip(PROPUESTOS, nodos_prop):
    print(f"  {nm:40s} {la:.4f}, {lo:.4f}  nodo {n:4d}  calle {calle_cercana(n)}")
confs = [
    ("Base camiones (24 puntos)", demanda, pesos, Parametros(**MODOS["camiones"].__dict__)),
    ("+5 puntos principales", demanda + top5, pesos + [1.0] * 5, Parametros(**MODOS["camiones"].__dict__)),
    ("+9 puntos", demanda + top9, pesos + [1.0] * 9, Parametros(**MODOS["camiones"].__dict__)),
    ("+9 puntos, mu=1.4 I0=4 umbral=0.03", demanda + top9, pesos + [1.0] * 9,
     Parametros(**{**MODOS["camiones"].__dict__, "mu": 1.4, "I0": 4.0, "umbral": 0.03})),
]
print("\nSimulaciones con puntos nuevos (en memoria)")
print(f"{'configuración':38} {'cobertura':>9} {'km':>7} {'dist. media':>11} {'tol. fallas':>11} {'aristas':>7} {'iter':>5}")
for nombre, dem, pes, par in confs:
    r, ind = correr(dem, pes, par)
    print(f"{nombre:38} {ind['cobertura_pct']:8.1f}% {ind['longitud_km']:7.2f} {ind['distancia_media_km']:10.2f}  {ind['tolerancia_fallas']:10.3f} "
          f"{len(r.aristas):7d} {r.iteraciones:5d}")

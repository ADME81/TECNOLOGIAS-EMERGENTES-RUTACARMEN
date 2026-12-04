"""Valida el recomendador de IA: agrega sus paradas, vuelve a simular y compara con el análisis manual."""
import csv, json, sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[1]
import numpy as np
sys.path.insert(0, str(RAIZ / "backend"))
from app.motor import indicadores, recomendador
from app.motor.physarum import MODOS, Parametros, simular
from app.motor.red import RedVial
from scipy.spatial import cKDTree
red = RedVial.desde_json(str(RAIZ / "datos") + "/grafo_carmen.json")
pob = np.array(json.load(open(str(RAIZ / "datos") + "/poblacion_esquinas.json"))["poblacion"])
pts = list(csv.DictReader(open(str(RAIZ / "datos") + "/puntos_demanda.csv", encoding="utf-8")))
dem = [red.nodo_mas_cercano(float(p["lat"]), float(p["lon"])) for p in pts]
W = [float(p["peso"]) for p in pts]
P = Parametros(**MODOS["camiones"].__dict__)
def cobpob(ar):
    d, _ = cKDTree(red.muestras_aristas(ar, 50)).query(red.xy, distance_upper_bound=500)
    return round(float(100 * pob[np.isfinite(d)].sum() / pob.sum()), 1)
base = simular(red, dem, W, P); ev = indicadores.evaluar(red, base.aristas, dem)
rec = recomendador.recomendar(red, base.aristas, pob, k=5)
out = {"base": {**{k: ev[k] for k in ("longitud_km", "cobertura_pct", "tolerancia_fallas", "distancia_media_km")}, "cob_pob": cobpob(base.aristas)}}
manual = [(18.6496, -91.8500), (18.6641, -91.8257), (18.6385, -91.7740), (18.6284, -91.8253), (18.6362, -91.8049)]
for nombre, nuevos in (("manual", [red.nodo_mas_cercano(a, b) for a, b in manual]), ("ia", [s["nodo"] for s in rec["sugerencias"]])):
    d = dem + nuevos
    r = simular(red, d, W + [1.0] * len(nuevos), P); e = indicadores.evaluar(red, r.aristas, d)
    out[nombre] = {**{k: e[k] for k in ("longitud_km", "cobertura_pct", "tolerancia_fallas", "distancia_media_km")}, "cob_pob": cobpob(r.aristas), "it": r.iteraciones}
print(json.dumps(out, indent=1))
json.dump(out, open(RAIZ / "datos" / "validacion_ia.json", "w"), indent=1)

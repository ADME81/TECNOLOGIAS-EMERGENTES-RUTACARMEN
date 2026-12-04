"""Pesos de los puntos de demanda con población del Censo 2020 (INEGI) por AGEB urbana.

Uso:  python scripts/pesos_inegi.py CARPETA
CARPETA debe tener, descomprimidos:
  ageb/  <- ageb_mza_urbana_04_cpv2020_csv.zip (Censo 2020, resultados por AGEB y manzana, Campeche)
  mg/    <- 04_campeche.zip del Marco Geoestadístico 2020 (solo se usan conjunto_de_datos/04a.*)
Requiere: pip install pyshp pyproj shapely
Escribe la columna peso de datos/puntos_demanda.csv y datos/pesos_inegi.json.
"""
import csv, json, sys
from pathlib import Path
import numpy as np, shapefile
from pyproj import Transformer
from shapely.geometry import shape

DL = sys.argv[1]
CSV = DL + "/ageb/ageb_mza_urbana_04_cpv2020/conjunto_de_datos/conjunto_de_datos_ageb_urbana_04_cpv2020.csv"
SHP = DL + "/mg/conjunto_de_datos/04a"
RAIZ = Path(__file__).resolve().parents[1]
PTS = RAIZ / "datos" / "puntos_demanda.csv"

# población por AGEB de Ciudad del Carmen (mun 003, loc 0001); filas de total de AGEB: MZA == 000
pob = {}
for r in csv.DictReader(open(CSV, encoding="utf-8-sig")):
    if r["MUN"] == "003" and r["LOC"] == "0001" and r["AGEB"] != "0000" and r["MZA"] == "000":
        pob[r["AGEB"]] = int(r["POBTOT"]) if r["POBTOT"].isdigit() else 0
print("AGEB con población:", len(pob), "total:", sum(pob.values()))

tr = Transformer.from_crs(open(SHP + ".prj").read(), "EPSG:4326", always_xy=True)
sf = shapefile.Reader(SHP, encoding="latin1")
campos = [f[0] for f in sf.fields[1:]]
cent = {}
for sr in sf.iterShapeRecords():
    a = dict(zip(campos, sr.record))
    if a["CVE_MUN"] == "003" and a["CVE_LOC"] == "0001" and a["CVE_AGEB"] in pob:
        c = shape(sr.shape.__geo_interface__).centroid
        lon, lat = tr.transform(c.x, c.y)
        cent[a["CVE_AGEB"]] = (lat, lon)
print("AGEB con polígono:", len(cent))

pts = list(csv.DictReader(open(PTS, encoding="utf-8")))
col = [i for i, p in enumerate(pts) if p["tipo"] == "colonia"]
lat0 = np.radians(18.645)
def xy(lat, lon): return np.array([lon * 111320 * np.cos(lat0), lat * 110574])
P = np.array([xy(float(pts[i]["lat"]), float(pts[i]["lon"])) for i in col])
asig = {i: 0 for i in col}
detalle = {}
for ag, (la, lo) in cent.items():
    d = np.linalg.norm(P - xy(la, lo), axis=1)
    j = col[int(d.argmin())]
    asig[j] += pob[ag]; detalle[ag] = pts[j]["nombre"]
media = np.mean([asig[i] for i in col])
pesos = []
for i, p in enumerate(pts):
    hab = asig.get(i)
    w = max(hab / media, 0.2) if hab is not None else 1.0
    pesos.append(round(float(w), 3))
    print(f'{p["id"]:>2} {p["nombre"][:34]:34} {p["tipo"]:12} {hab if hab is not None else "-":>7}  peso {w:.2f}')
json.dump({"pesos": pesos, "habitantes": {pts[i]["nombre"]: asig[i] for i in col}, "total_asignado": int(sum(asig.values())),
           "agebs": len(cent), "metodo": "AGEB urbana asignada a la colonia más cercana a su centroide; peso = habitantes / promedio de las 18 colonias; equipamientos y accesos = 1.0"},
          open(RAIZ / "datos" / "pesos_inegi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

for p, w in zip(pts, pesos):
    p["peso"] = f"{w:.3f}"
    p["fuente_peso"] = ("INEGI Censo 2020 por AGEB (AGEB asignadas a la colonia más cercana)" if p["tipo"] == "colonia"
                        else "punto promedio (atrae viajes; sin población propia)")
with open(PTS, "w", encoding="utf-8", newline="") as f:
    wr = csv.DictWriter(f, fieldnames=list(pts[0].keys())); wr.writeheader(); wr.writerows(pts)
print("Actualizado", PTS)

# ---------------------------------------------------------------- población por esquina (para el recomendador de IA)
# Cada AGEB reparte su población por partes iguales entre las esquinas del grafo que caen dentro de su polígono;
# si ninguna cae dentro, toda su población va a la esquina más cercana a su centro.
from shapely.geometry import Point
grafo = json.load(open(RAIZ / "datos" / "grafo_carmen.json", encoding="utf-8"))
nodos = sorted(grafo["nodos"], key=lambda n: n["id"])
inv = Transformer.from_crs("EPSG:4326", open(SHP + ".prj").read(), always_xy=True)
nxy = [inv.transform(n["lon"], n["lat"]) for n in nodos]
pob_nodo = [0.0] * len(nodos)
for sr in sf.iterShapeRecords():
    a = dict(zip(campos, sr.record))
    if a["CVE_MUN"] != "003" or a["CVE_LOC"] != "0001" or a["CVE_AGEB"] not in pob:
        continue
    poli = shape(sr.shape.__geo_interface__)
    dentro = [i for i, (x, y) in enumerate(nxy) if poli.contains(Point(x, y))]
    if not dentro:
        c = poli.centroid
        dentro = [min(range(len(nxy)), key=lambda i: (nxy[i][0] - c.x) ** 2 + (nxy[i][1] - c.y) ** 2)]
    for i in dentro:
        pob_nodo[i] += pob[a["CVE_AGEB"]] / len(dentro)
json.dump({"fuente": "INEGI, Censo de Población y Vivienda 2020 por AGEB urbana y Marco Geoestadístico 2020",
           "metodo": "población de cada AGEB repartida por partes iguales entre las esquinas del grafo dentro de su polígono",
           "total": round(sum(pob_nodo)), "poblacion": [round(p, 1) for p in pob_nodo]},
          open(RAIZ / "datos" / "poblacion_esquinas.json", "w", encoding="utf-8"), ensure_ascii=False)
print("Población por esquina:", round(sum(pob_nodo)), "habitantes en", sum(1 for p in pob_nodo if p > 0), "esquinas")

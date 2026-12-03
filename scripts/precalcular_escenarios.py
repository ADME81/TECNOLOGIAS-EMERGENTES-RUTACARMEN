"""Precalcula los escenarios de demostración (datos/escenarios_semilla.json).

- Escenario: red de camión urbano (propuesta base, con caminos alternos y pesos de población del INEGI).
- Se le aplica una falla: una zona inundada de 200 m de radio sobre la Calle 21, para medir su resiliencia.
"""
import csv
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))

from app.motor import fallas, indicadores  # noqa: E402
from app.motor.physarum import MODOS, simular  # noqa: E402
from app.motor.red import RedVial  # noqa: E402

red = RedVial.desde_json(RAIZ / "datos" / "grafo_carmen.json")
puntos = [{"id": i + 1, "nombre": r["nombre"], "lat": float(r["lat"]), "lon": float(r["lon"]), "peso": float(r["peso"])}
          for i, r in enumerate(csv.DictReader(open(RAIZ / "datos" / "puntos_demanda.csv", encoding="utf-8")))]
nodos = list(dict.fromkeys(red.nodo_mas_cercano(p["lat"], p["lon"]) for p in puntos))
ref = indicadores.referencias(red, nodos)

salida, resultados = [], {}
for nombre, modo in (("Red de camión urbano · propuesta base", "camiones"),):
    t0 = time.time()
    p = MODOS[modo]
    r = simular(red, nodos, [pt["peso"] for pt in puntos], params=p)
    ev = indicadores.evaluar(red, r.aristas, nodos)
    norm = indicadores.normalizados(ev, ref)
    resultados[modo] = r
    salida.append({
        "nombre": nombre, "modo": modo, "parametros": asdict(p), "estado": "terminado", "avance": 1.0, "publicado": True,
        "mensaje": "Escenario precalculado de demostración.", "iteraciones": r.iteraciones, "convergio": r.convergio,
        "reparada": r.reparada, "segundos": round(time.time() - t0, 2), "nodos_demanda": nodos, "puntos": puntos,
        "aristas": r.aristas, "conductividad": [round(float(x), 4) for x in r.D], "convergencia": r.convergencia,
        "historial": r.historial,
        "indicadores": {"num_aristas": ev["num_aristas"], "longitud_km": ev["longitud_km"], "distancia_media_km": ev["distancia_media_km"],
                        "tolerancia_fallas": ev["tolerancia_fallas"], "cobertura_pct": ev["cobertura_pct"],
                        "costo_relativo": norm.get("costo_relativo"), "eficiencia_relativa": norm.get("eficiencia_relativa")},
    })
    print(nombre, ev, norm, f"{r.iteraciones} it")

# punto fijo sobre la Calle 21, el mismo de la presentación
lat, lon, calle = 18.645982, -91.8120275, "Calle 21"
for esc, modo in zip(salida, ("camiones",)):
    r = resultados[modo]
    cerradas = fallas.aristas_en_radio(red, r.aristas, lat, lon, 200)
    res = fallas.simular_falla(red, r.aristas, nodos, cerradas)
    esc["fallas"] = [{"descripcion": f"Inundación de 200 m de radio en {calle} ({lat:.5f}, {lon:.5f})",
                      "aristas_cerradas": res["aristas_cerradas"], "resultado": res}]
    print(modo, "falla:", {k: res[k] for k in ("puntos_desconectados", "aumento_distancia_pct", "cobertura_perdida_pct")})

(RAIZ / "datos" / "escenarios_semilla.json").write_text(json.dumps({"escenarios": salida}, ensure_ascii=False))

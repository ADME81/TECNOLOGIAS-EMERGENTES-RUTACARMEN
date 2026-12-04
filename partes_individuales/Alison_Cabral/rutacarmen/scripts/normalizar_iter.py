"""Normaliza el ITER 2020 del INEGI (Principales resultados por localidad) de Campeche.

Uso:  python scripts/normalizar_iter.py ENTRADA.csv
ENTRADA es conjunto_de_datos_iter_04CSV20.csv, tal como lo da el INEGI o exportado desde Excel/Numbers
(esos programas convierten las claves a números y pierden los ceros: 0001 -> 1; aquí se reponen).
Escribe datos/iter_campeche_2020.csv, que la aplicación lee para las cifras de Ciudad del Carmen.

Qué se normaliza:
- Claves con sus ceros (ENTIDAD 2 dígitos, MUN 3, LOC 4) y una clave única CVEGEO = ENTIDAD + MUN + LOC.
- TIPO_FILA: distingue las filas de totales (entidad, municipio, agregados de 1 y 2 viviendas) de las localidades.
- LONGITUD y LATITUD en grados-minutos-segundos (91°50'11.220" W) -> LON y LAT en grados decimales (-91.83645).
- ALTITUD como número entero (algunas hojas de cálculo la dejan como texto: '00-2' = -2 m).
- '*' (dato reservado por confidencialidad) y 'N/A' (no aplica) -> celda vacía, para que no se confundan con 0.
- Conteos como enteros y promedios (PROM_OCUP, GRAPROES...) con 2 decimales.
"""
import csv
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "datos" / "iter_campeche_2020.csv"
DECIMALES = {"PROM_HNV", "GRAPROES", "GRAPROES_F", "GRAPROES_M", "PROM_OCUP", "PRO_OCUP_C"}
VACIOS = {"", "*", "N/A", "N/D"}


def entero(v: str) -> int:
    # "0001", "1" o "1.0" -> 1
    return int(float(v))


def grados(v: str):
    # 91°50'11.220" W -> -91.836450 ; vacío o formato desconocido -> None
    m = re.match(r"\s*(\d+)°\s*(\d+)'\s*([\d.]+)\"\s*([NSEW])", v or "")
    if not m:
        return None
    g = int(m[1]) + int(m[2]) / 60 + float(m[3]) / 3600
    return round(-g if m[4] in "WS" else g, 6)


def altitud(v: str):
    v = (v or "").strip()
    if v in VACIOS:
        return None
    return int(float(re.sub(r"^0+(?=-)", "", v)))  # '00-2' -> -2


def tipo_fila(mun: int, loc: int) -> str:
    if mun == 0 and loc == 0:
        return "total_entidad"
    if loc == 0:
        return "total_municipio"
    if loc == 9998:
        return "agregado_localidades_1_vivienda"
    if loc == 9999:
        return "agregado_localidades_2_viviendas"
    return "localidad"


def normalizar(entrada: Path, salida: Path = SALIDA) -> dict:
    with open(entrada, encoding="utf-8-sig", newline="") as f:
        lector = csv.reader(f)
        hdr = [h.strip() for h in next(lector)]
        filas = list(lector)
    i = {h: k for k, h in enumerate(hdr)}  # posición de cada columna
    indicadores = hdr[i["POBTOT"]:]        # de POBTOT en adelante son cifras
    cols = ["CVEGEO", "TIPO_FILA", "ENTIDAD", "NOM_ENT", "MUN", "NOM_MUN", "LOC", "NOM_LOC", "LON", "LAT", "ALTITUD"] + indicadores
    reservadas = 0
    with open(salida, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in filas:
            ent, mun, loc = entero(r[i["ENTIDAD"]]), entero(r[i["MUN"]]), entero(r[i["LOC"]])
            fila = [f"{ent:02d}{mun:03d}{loc:04d}", tipo_fila(mun, loc), f"{ent:02d}", r[i["NOM_ENT"]].strip(),
                    f"{mun:03d}", r[i["NOM_MUN"]].strip(), f"{loc:04d}", r[i["NOM_LOC"]].strip(),
                    grados(r[i["LONGITUD"]]), grados(r[i["LATITUD"]]), altitud(r[i["ALTITUD"]])]
            for h in indicadores:
                v = r[i[h]].strip()
                if v in VACIOS:
                    reservadas += v == "*"
                    fila.append("")
                else:
                    fila.append(round(float(v), 2) if h in DECIMALES else entero(v))
            w.writerow(["" if x is None else x for x in fila])
    return {"filas": len(filas), "columnas": len(cols), "celdas_reservadas": reservadas, "salida": str(salida)}


if __name__ == "__main__":
    print(normalizar(Path(sys.argv[1])))

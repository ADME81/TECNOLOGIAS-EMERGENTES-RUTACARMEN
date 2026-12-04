"""Migración de datos de RutaCarmen entre dos bases (por ejemplo, SQLite local -> Supabase o SQLite del equipo destino).

Copia las 8 tablas en orden de dependencias, conserva los identificadores y al final compara el número de
registros de cada tabla en origen y destino. Escribe una línea por tabla en datos/bitacora_migracion.csv.

Uso (desde la carpeta backend, con el entorno virtual activo):
    python ../scripts/migrar_datos.py --origen sqlite:///../rutacarmen.db --destino "postgresql+psycopg://..."
El destino debe estar vacío; si ya tiene registros el script se detiene sin escribir nada.
"""
import argparse
import csv
import sys
import time
from datetime import datetime
from pathlib import Path

from sqlalchemy import create_engine, func, select, text

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))
from app.db import Base  # noqa: E402  (solo se usa el modelo de tablas, no la conexión configurada)

ORDEN = ["usuarios", "puntos_demanda", "rutas_actuales", "escenarios", "iteraciones_escenario",
         "indicadores_escenario", "fallas_simuladas", "opiniones"]


def conteos(eng):
    with eng.connect() as c:
        return {t: c.execute(select(func.count()).select_from(Base.metadata.tables[t])).scalar_one() for t in ORDEN}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--origen", required=True)
    ap.add_argument("--destino", required=True)
    ap.add_argument("--responsable", default="")
    a = ap.parse_args()
    t0 = time.time()
    origen, destino = create_engine(a.origen), create_engine(a.destino)
    Base.metadata.create_all(destino)
    antes = conteos(destino)
    if any(antes.values()):
        sys.exit(f"El destino ya tiene datos: {antes}. Usa una base vacía.")
    n_origen = conteos(origen)
    with origen.connect() as co, destino.begin() as cd:
        for t in ORDEN:
            tabla = Base.metadata.tables[t]
            filas = [dict(r._mapping) for r in co.execute(select(tabla))]
            if filas:
                cd.execute(tabla.insert(), filas)
            print(f"  {t:24s} copiados {len(filas):6d}")
        if destino.dialect.name == "postgresql":   # deja las secuencias de id después del último registro
            for t in ORDEN:
                if "id" in Base.metadata.tables[t].c:
                    cd.execute(text(f"SELECT setval(pg_get_serial_sequence('{t}', 'id'), COALESCE(MAX(id), 1)) FROM {t}"))
    n_destino = conteos(destino)
    seg = time.time() - t0
    ok = n_origen == n_destino
    print(f"\n{'tabla':24s} {'origen':>7s} {'destino':>8s}  resultado")
    for t in ORDEN:
        print(f"{t:24s} {n_origen[t]:7d} {n_destino[t]:8d}  {'OK' if n_origen[t] == n_destino[t] else 'DIFERENCIA'}")
    print(f"\nTotal {sum(n_origen.values())} registros en {seg:.1f} s · {'sin pérdida' if ok else 'REVISAR DIFERENCIAS'}")
    bit = RAIZ / "datos" / "bitacora_migracion.csv"
    nuevo = not bit.exists()
    with open(bit, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(["fecha", "responsable", "origen", "destino", "tabla", "registros_origen", "registros_destino", "resultado"])
        fecha = datetime.now().isoformat(timespec="minutes")
        for t in ORDEN:
            w.writerow([fecha, a.responsable, origen.url.render_as_string(hide_password=True), destino.url.render_as_string(hide_password=True),
                        t, n_origen[t], n_destino[t], "OK" if n_origen[t] == n_destino[t] else "DIFERENCIA"])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

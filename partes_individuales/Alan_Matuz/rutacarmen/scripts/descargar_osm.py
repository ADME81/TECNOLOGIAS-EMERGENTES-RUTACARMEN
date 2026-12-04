"""Descarga las teselas de OpenStreetMap de Ciudad del Carmen (paso previo a construir_grafo.py).

Usa la API pública de OSM (máximo una petición cada 1.5 s, según su política de uso).
Salida: datos/osm_teselas/tNN.osm
"""
import time
import urllib.request
from pathlib import Path

DESTINO = Path(__file__).resolve().parents[1] / "datos" / "osm_teselas"
OESTE, SUR, ESTE, NORTE = -91.86, 18.615, -91.765, 18.675   # zona urbana de la Isla del Carmen
PASO = 0.02
CABECERAS = {"User-Agent": "RutaCarmen-proyecto-escolar-UNACAR/1.0"}


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    k, x = 0, OESTE
    while x < ESTE - 1e-9:
        y = SUR
        while y < NORTE - 1e-9:
            bbox = f"{x:.3f},{y:.3f},{min(x + PASO, ESTE):.3f},{min(y + PASO, NORTE):.3f}"
            archivo = DESTINO / f"t{k:02d}.osm"
            if not archivo.exists():
                url = "https://api.openstreetmap.org/api/0.6/map?bbox=" + bbox
                archivo.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers=CABECERAS), timeout=120).read())
                time.sleep(1.5)
            print(k, bbox, archivo.stat().st_size, "bytes")
            k, y = k + 1, y + PASO
        x += PASO


if __name__ == "__main__":
    main()

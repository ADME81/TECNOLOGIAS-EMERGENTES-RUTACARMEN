"""Construye el grafo vial simplificado de Ciudad del Carmen (SS1).

Entrada : teselas .osm descargadas de la API de OpenStreetMap (datos/osm_teselas/)
Salida  : datos/grafo_carmen.json  (nodos con lat/lon, aristas con longitud en metros)

Pasos: unir teselas -> grafo OSMnx -> filtrar vías vehiculares -> simplificar ->
agrupar intersecciones por celdas -> componente conexa mayor -> grafo no dirigido.
Datos (c) colaboradores de OpenStreetMap, licencia ODbL.
"""
import glob, json, sys, xml.etree.ElementTree as ET
from pathlib import Path
import networkx as nx
import osmnx as ox

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "datos"
VIAS_TODAS = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential",
        "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link"}
VIAS_PRINCIPALES = VIAS_TODAS - {"residential"}
VIAS = VIAS_PRINCIPALES if "--principales" in sys.argv else VIAS_TODAS
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
CELDA_M = float(ARGS[0]) if ARGS else 150.0


def unir_teselas(salida: Path) -> None:
    nodos, vias = {}, {}
    for f in sorted(glob.glob(str(DATOS / "osm_teselas" / "*.osm"))):
        raiz = ET.parse(f).getroot()
        for n in raiz.findall("node"):
            nodos[n.get("id")] = n
        for w in raiz.findall("way"):
            vias[w.get("id")] = w
    osm = ET.Element("osm", version="0.6", generator="RutaCarmen")
    for n in nodos.values():
        osm.append(n)
    for w in vias.values():
        osm.append(w)
    ET.ElementTree(osm).write(salida, encoding="utf-8", xml_declaration=True)


def main() -> None:
    unido = DATOS / "carmen_unido.osm"
    unir_teselas(unido)
    ox.settings.useful_tags_way = ["highway", "name", "oneway", "lanes", "maxspeed"]
    G = ox.graph_from_xml(unido, simplify=False, retain_all=True)
    quitar = [(u, v, k) for u, v, k, d in G.edges(keys=True, data=True)
              if not (set(d.get("highway") if isinstance(d.get("highway"), list) else [d.get("highway")]) & VIAS)]
    G.remove_edges_from(quitar)
    G.remove_nodes_from(list(nx.isolates(G)))
    G = ox.simplify_graph(G)
    G = ox.truncate.largest_component(G, strongly=False)
    Gp = ox.project_graph(G)
    # Agrupamiento por celdas de CELDA_M metros: cada celda se vuelve un nodo (centroide de sus
    # intersecciones). A diferencia de la consolidación por buffer, el tamaño de cada grupo está
    # acotado, por lo que no se forman nodos "estrella" en colonias con manzanas pequeñas.
    celda = {n: (int(d["x"] // CELDA_M), int(d["y"] // CELDA_M)) for n, d in Gp.nodes(data=True)}
    grupos = {}
    for n, c in celda.items():
        grupos.setdefault(c, []).append(n)
    idx = {c: i for i, c in enumerate(grupos)}
    U = nx.Graph()
    for c, miembros in grupos.items():
        lat = sum(G.nodes[m]["y"] for m in miembros) / len(miembros)
        lon = sum(G.nodes[m]["x"] for m in miembros) / len(miembros)
        U.add_node(idx[c], lat=round(lat, 6), lon=round(lon, 6))
    for u, v, d in Gp.edges(data=True):
        a, b = idx[celda[u]], idx[celda[v]]
        if a == b:
            continue
        L = float(d.get("length", 0)) or 1.0
        hw = d.get("highway"); hw = hw[0] if isinstance(hw, list) else hw
        nombre = d.get("name"); nombre = nombre[0] if isinstance(nombre, list) else nombre
        if U.has_edge(a, b) and U[a][b]["L"] <= L:
            continue
        U.add_edge(a, b, L=round(L, 1), tipo=hw or "", nombre=nombre or "")
    U = U.subgraph(max(nx.connected_components(U), key=len)).copy()
    U = nx.convert_node_labels_to_integers(U)
    out = {
        "fuente": "OpenStreetMap (ODbL), API 0.6, bbox -91.86,18.615,-91.765,18.675",
        "celda_m": CELDA_M,
        "nodos": [{"id": n, "lat": d["lat"], "lon": d["lon"]} for n, d in U.nodes(data=True)],
        "aristas": [{"u": u, "v": v, "L": d["L"], "tipo": d["tipo"], "nombre": d["nombre"]} for u, v, d in U.edges(data=True)],
    }
    (DATOS / "grafo_carmen.json").write_text(json.dumps(out, ensure_ascii=False))
    km = sum(e["L"] for e in out["aristas"]) / 1000
    print(f"nodos={U.number_of_nodes()} aristas={U.number_of_edges()} km={km:.1f}")
    unido.unlink()


if __name__ == "__main__":
    main()

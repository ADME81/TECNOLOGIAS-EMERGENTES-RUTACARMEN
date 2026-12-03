"""Pruebas unitarias de SS1-SS4 (motor de simulación, indicadores y fallas)."""
import networkx as nx
import numpy as np
import pytest
import scipy.sparse as sp

from app.motor import fallas, indicadores
from app.motor.physarum import MODOS, Parametros, _laplaciana, resolver_presiones, simular
from app.motor.red import RedVial


# Auxiliar: construye una RedVial pequeña a partir de una lista de aristas (u, v, L) y coordenadas
def red_desde(aristas, coords):
    return RedVial.desde_dict({
        "nodos": [{"id": i, "lat": la, "lon": lo} for i, (la, lo) in enumerate(coords)],
        "aristas": [{"u": u, "v": v, "L": L} for u, v, L in aristas],
    })


# Red de prueba con dos caminos posibles entre el nodo 0 y el 4 (uno de 3 km y otro de 2 km)
@pytest.fixture
def dos_caminos():
    # 0 -> 4 por arriba (0-1-2-4, 3 km) o por abajo (0-3-4, 2 km): el corto es por abajo
    coords = [(18.640, -91.84), (18.650, -91.83), (18.650, -91.82), (18.630, -91.825), (18.640, -91.81)]
    return red_desde([(0, 1, 1000), (1, 2, 1000), (2, 4, 1000), (0, 3, 1000), (3, 4, 1000)], coords)


# Red de prueba en forma de cuadrícula (16 nodos, 24 aristas)
@pytest.fixture
def malla():
    # malla de 4x4 nodos con 300 m entre nodos
    coords, aristas = [], []
    for i in range(4):
        for j in range(4):
            coords.append((18.63 + i * 0.0027, -91.84 + j * 0.0028))
    for i in range(4):
        for j in range(4):
            n = i * 4 + j
            if j < 3:
                aristas.append((n, n + 1, 300))
            if i < 3:
                aristas.append((n, n + 4, 300))
    return red_desde(aristas, coords)


# Los nodos deben ir numerados desde 0; si no, la carga falla
def test_carga_y_validacion_de_ids():
    with pytest.raises(ValueError):
        RedVial.desde_dict({"nodos": [{"id": 3, "lat": 0, "lon": 0}], "aristas": []})


# Ley de Kirchhoff: en cada nodo, lo que entra menos lo que sale debe ser igual a b
def test_kirchhoff_conserva_el_flujo(malla):
    g = np.full(malla.m, 2.0)
    A = _laplaciana(malla, g)
    b = np.zeros(malla.n)
    b[0], b[15] = 1.0, -1.0
    p = resolver_presiones(A, b, tierra=15)
    Q = g * (p[malla.u] - p[malla.v])
    neto = np.zeros(malla.n)
    np.add.at(neto, malla.u, Q)
    np.add.at(neto, malla.v, -Q)
    assert np.allclose(neto, b, atol=1e-6)        # entra 1 en la fuente, sale 1 en el sumidero
    assert p[15] == 0.0


# El gradiente conjugado debe dar la misma solución que el método directo (spsolve)
def test_solucion_igual_con_gradiente_conjugado_y_directo(malla):
    g = np.linspace(0.5, 3.0, malla.m)
    A = _laplaciana(malla, g)
    b = np.zeros(malla.n); b[5], b[10] = 2.0, -2.0
    p_cg = resolver_presiones(A, b, tierra=10)
    mask = np.arange(malla.n) != 10
    p_lu = np.zeros(malla.n)
    p_lu[mask] = sp.linalg.spsolve(A[mask][:, mask].tocsc(), b[mask])
    assert np.allclose(p_cg, p_lu, atol=1e-6)


# Con dos puntos, el moho debe quedarse con el mismo camino que Dijkstra (en ambas estrategias)
@pytest.mark.parametrize("estrategia", ["promedio", "aleatoria"])
def test_converge_al_camino_mas_corto_de_dijkstra(dos_caminos, estrategia):
    r = simular(dos_caminos, [0, 4], params=Parametros(mu=2.0, I0=1.0, iteraciones=800, estrategia=estrategia))
    camino = nx.shortest_path(dos_caminos.grafo(), 0, 4, weight="L")
    esperado = sorted(dos_caminos.grafo()[a][b]["e"] for a, b in zip(camino, camino[1:]))
    assert r.aristas == esperado


# Misma entrada = mismo resultado; la red final queda conectada y el historial completo
def test_simulacion_reproducible_y_converge(malla):
    p = Parametros(mu=1.8, I0=2.0, iteraciones=500)
    r1 = simular(malla, [0, 3, 12, 15], params=p)
    r2 = simular(malla, [0, 3, 12, 15], params=Parametros(mu=1.8, I0=2.0, iteraciones=500))
    assert r1.convergio and r1.iteraciones < 500
    assert np.allclose(r1.D, r2.D)
    G = malla.grafo(r1.aristas)
    assert nx.is_connected(G) and {0, 3, 12, 15} <= set(G.nodes)
    assert r1.historial[0]["it"] == 0 and r1.historial[-1]["it"] == r1.iteraciones


# Un mu menor deja más tubos (más caminos alternos) que un mu mayor
def test_mu_controla_la_redundancia(malla):
    dem = [0, 3, 12, 15, 5, 10]
    alta = simular(malla, dem, params=Parametros(mu=2.2, I0=1.0))
    baja = simular(malla, dem, params=Parametros(mu=1.0, I0=3.0))
    assert len(baja.aristas) > len(alta.aristas)


# La función de avance se llama en cada iteración, empezando en la 1
def test_callback_de_avance(malla):
    vistos = []
    simular(malla, [0, 15], params=Parametros(iteraciones=30), al_avanzar=lambda i, n: vistos.append(i))
    assert vistos[0] == 1


@pytest.mark.parametrize("cambios,msg", [({"mu": 9}, "mu"), ({"I0": 0}, "I0"), ({"iteraciones": 5}, "iteraciones"),
                                         ({"dt": 2}, "dt"), ({"umbral": 0}, "umbral"), ({"estrategia": "x"}, "estrategia")])
# Cada parámetro fuera de rango produce un error con su nombre en el mensaje
def test_parametros_invalidos(malla, cambios, msg):
    with pytest.raises(ValueError, match=msg):
        simular(malla, [0, 15], params=Parametros(**cambios))


# Se rechazan simulaciones con un solo punto distinto o con pesos negativos
def test_requiere_dos_puntos_y_pesos_positivos(malla):
    with pytest.raises(ValueError):
        simular(malla, [0, 0])
    with pytest.raises(ValueError):
        simular(malla, [0, 15], pesos=[1, -1])


def test_poda_repara_si_la_red_queda_desconectada(malla):
    # solo sobreviven tubos aislados: la poda debe reconectar los cuatro puntos (riesgo R01)
    from app.motor.physarum import _poda
    D = np.full(malla.m, 1e-4)
    D[0] = 1.0
    aristas, reparada = _poda(malla, D, [0, 15, 3, 12], umbral=0.5)
    G = malla.grafo(aristas)
    assert reparada and nx.is_connected(G) and {0, 15, 3, 12} <= set(G.nodes)


# Los modos predefinidos (MODOS) deben tener parámetros válidos
def test_modos_validos():
    for p in MODOS.values():
        p.validar()


# Indicadores en una red donde se conoce el resultado a mano
def test_indicadores_en_grafo_conocido(dos_caminos):
    ev = indicadores.evaluar(dos_caminos, [3, 4], [0, 4])
    assert ev["longitud_km"] == 2.0 and ev["distancia_media_km"] == 2.0
    assert ev["tolerancia_fallas"] == 0.0           # ambas aristas son puente
    ciclo = indicadores.evaluar(dos_caminos, range(5), [0, 4])
    assert ciclo["tolerancia_fallas"] == 1.0         # en un ciclo ninguna arista es puente
    assert 0 < ev["cobertura_pct"] <= 100


# El árbol mínimo nunca es más largo que la red completa; la red completa tiene eficiencia 1
def test_referencias_y_normalizados(malla):
    dem = [0, 3, 12, 15]
    ref = indicadores.referencias(malla, dem)
    assert ref["arbol_minimo"]["longitud_km"] <= ref["red_completa"]["longitud_km"]
    n = indicadores.normalizados(ref["red_completa"], ref)
    assert n["eficiencia_relativa"] == 1.0 and n["costo_relativo"] >= 1.0


# Una ruta capturada por puntos se convierte en las aristas correctas del grafo
def test_aristas_de_ruta(dos_caminos):
    ar = indicadores.aristas_de_ruta(dos_caminos, [(18.640, -91.84), (18.630, -91.825), (18.640, -91.81)])
    assert ar == [3, 4]


# Cerrar la única arista que une dos puntos los deja desconectados
def test_falla_que_desconecta(dos_caminos):
    res = fallas.simular_falla(dos_caminos, [3, 4], [0, 4], cerradas=[3])
    assert res["puntos_desconectados"] == 1 and res["pares_sin_conexion"] == 1


# Si hay camino alterno, nadie se desconecta pero la distancia aumenta (2 km -> 3 km = +50 %)
def test_falla_con_camino_alterno(dos_caminos):
    res = fallas.simular_falla(dos_caminos, range(5), [0, 4], cerradas=[3])
    assert res["puntos_desconectados"] == 0
    assert res["distancia_media_antes_km"] == 2.0 and res["distancia_media_despues_km"] == 3.0
    assert res["aumento_distancia_pct"] == 50.0
    assert set(res["aristas_criticas"]) == {0, 1, 2, 4}   # sin la arista 3 la red es un camino


# La zona inundada encuentra las aristas cercanas y la distancia a la red es correcta
def test_zona_inundada_y_distancia(dos_caminos):
    cerca = fallas.aristas_en_radio(dos_caminos, range(5), 18.630, -91.825, 50)
    assert set(cerca) == {3, 4}
    d = fallas.distancia_a_red(dos_caminos, [3, 4], 18.630, -91.825)
    assert d["distancia_m"] < 15 and d["dentro_de_500m"]

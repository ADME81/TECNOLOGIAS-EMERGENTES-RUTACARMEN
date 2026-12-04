"""Pruebas de la inteligencia artificial: recomendador k-means y asistente."""
import numpy as np

from app import asistente
from app.motor import recomendador
from app.motor.red import RedVial


# Red de prueba: una línea al oeste y un barrio lejano al este unido por una calle de 4 km
def linea_y_barrio():
    # una red en línea (0-1-2) y un barrio lejano (3-4-5) unido por una calle larga 2-3
    coords = [(18.640, -91.84), (18.640, -91.835), (18.640, -91.83), (18.660, -91.80), (18.661, -91.80), (18.662, -91.80)]
    ar = [(0, 1, 500), (1, 2, 500), (2, 3, 4000), (3, 4, 110), (4, 5, 110)]
    return RedVial.desde_dict({"nodos": [{"id": i, "lat": a, "lon": b} for i, (a, b) in enumerate(coords)],
                               "aristas": [{"u": u, "v": v, "L": L} for u, v, L in ar]})


# k-means separa dos grupos de puntos claramente distintos
def test_kmeans_encuentra_dos_grupos_ponderados():
    X = np.array([[0, 0], [1, 0], [0, 1], [100, 100], [101, 100], [100, 101]], float)
    w = np.array([1, 1, 1, 10, 10, 10], float)
    C, et, inercia, it = recomendador.kmeans_ponderado(X, w, 2, semilla=1)
    assert len(set(et[:3])) == 1 and len(set(et[3:])) == 1 and et[0] != et[3]
    assert inercia < 20 and it >= 1


# Si la red solo cubre el oeste, la parada sugerida cae en el barrio del este
def test_recomienda_en_la_zona_sin_cobertura_con_mas_gente():
    red = linea_y_barrio()
    pob = [100, 100, 100, 500, 800, 500]
    r = recomendador.recomendar(red, [0, 1], pob, k=1)       # la red solo cubre el oeste
    assert r["esquinas_sin_cobertura"] == 3
    assert r["poblacion_sin_cobertura"] == 1800
    s = r["sugerencias"][0]
    assert s["nodo"] in (3, 4, 5) and s["poblacion_que_cubriria"] == 1800


# Si toda la red ya está cubierta, no hay nada que sugerir
def test_sin_huecos_no_hay_sugerencias():
    red = linea_y_barrio()
    r = recomendador.recomendar(red, list(range(red.m)), None, k=3)
    assert r["sugerencias"] == [] and r["cobertura_poblacion_pct"] == 100.0


CTX = {"nombre": "Camiones", "iteraciones": 175, "convergio": True, "parametros": {"mu": 1.5, "I0": 3.0},
       "indicadores": {"longitud_km": 17.5, "distancia_media_km": 1.99, "tolerancia_fallas": 0.875, "cobertura_pct": 85.1},
       "puntos_de_demanda": 24, "red_vial_km": 192.8}


# Sin claves de API responde el explicador local según las palabras de la pregunta
def test_asistente_local_responde_segun_la_pregunta(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    r = asistente.responder("¿Qué pasa si se inunda una calle?", CTX)
    assert r["fuente"] == "explicador local" and "0.88" in r["respuesta"]
    assert "85.1" in asistente.responder("¿Llega cerca de mi colonia?", CTX)["respuesta"]
    assert "17.5" in asistente.responder("hola", CTX)["respuesta"]


# Con las cifras del ITER, el explicador local responde sobre viviendas sin automóvil
def test_asistente_usa_cifras_de_la_ciudad(monkeypatch):
    for k in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "NVIDIA_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    ciudad = {"poblacion": 191238, "viviendas_habitadas": 55559, "pct_viviendas_sin_auto": 54.2,
              "pct_viviendas_con_moto": 12.8, "pct_viviendas_con_bici": 15.2, "adultos_mayores": 11143}
    c = asistente.contexto({"nombre": "Prueba", "indicadores": CTX["indicadores"], "nodos_demanda": [1, 2]}, None, ciudad)
    r = asistente.responder("¿Cuántas familias no tienen carro?", c)
    assert "54.2" in r["respuesta"] and "191,238" in r["respuesta"]


# Con clave de Gemini (y sin NVIDIA) se usa Gemini antes que Claude
def test_asistente_usa_gemini_si_hay_clave_gratuita(monkeypatch):
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "clave-gratuita")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "otra")
    monkeypatch.delenv("ASISTENTE_MODELO", raising=False)
    monkeypatch.setattr(asistente, "preguntar_gemini", lambda p, c, k, m: f"Gemini {m}")
    r = asistente.responder("¿Es buena red?", CTX)
    assert r["fuente"] == "modelo de lenguaje" and r["respuesta"] == "Gemini gemini-flash-latest"


# Con clave de Claude se usa el modelo; si falla (timeout), responde el explicador local
def test_asistente_usa_el_modelo_si_hay_clave_y_respalda_si_falla(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    monkeypatch.delenv("ASISTENTE_MODELO", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "clave-de-prueba")
    monkeypatch.setattr(asistente, "preguntar_llm", lambda p, c, k, m: "Respuesta del modelo")
    assert asistente.responder("¿Es buena red?", CTX) == {"respuesta": "Respuesta del modelo", "fuente": "modelo de lenguaje", "modelo": "claude-haiku-5-5"}

    def falla(*a):
        raise TimeoutError()
    monkeypatch.setattr(asistente, "preguntar_llm", falla)
    r = asistente.responder("¿Es buena red?", CTX)
    assert r["fuente"] == "explicador local" and "TimeoutError" in r["nota"]


# NVIDIA tiene prioridad; se simula su respuesta HTTP y se revisa lo que se envió
def test_asistente_usa_nvidia_primero_y_lee_su_respuesta(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-prueba")
    monkeypatch.setenv("GEMINI_API_KEY", "otra")
    monkeypatch.delenv("ASISTENTE_MODELO", raising=False)
    enviado = {}

    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b'{"choices":[{"message":{"content":" La red cubre 85.1 %. "}}]}'

    def abrir(req, timeout):
        enviado["url"], enviado["auth"] = req.full_url, req.get_header("Authorization")
        enviado["cuerpo"] = __import__("json").loads(req.data)
        return Resp()
    monkeypatch.setattr(asistente.urllib.request, "urlopen", abrir)
    r = asistente.responder("¿Llega a mi colonia?", CTX)
    assert r == {"respuesta": "La red cubre 85.1 %.", "fuente": "modelo de lenguaje", "modelo": "nvidia/nemotron-3.5-lightning-30b-a3b"}
    assert enviado["url"].startswith("https://integrate.api.nvidia.com") and enviado["auth"] == "Bearer nvapi-prueba"
    assert enviado["cuerpo"]["messages"][0]["role"] == "system" and enviado["cuerpo"]["chat_template_kwargs"]["enable_thinking"] is False

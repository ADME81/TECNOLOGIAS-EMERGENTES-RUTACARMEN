"""Pruebas de integración de la API (SS6, SS7) con una base SQLite temporal."""
import importlib
import os

import pytest
from fastapi.testclient import TestClient


# Cliente de prueba de la API con una base SQLite temporal (se recargan los módulos para que tomen la nueva base)
@pytest.fixture(scope="module")
def cli(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "prueba.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{db}"
    os.environ["JWT_SECRETO"] = "secreto-de-pruebas-con-longitud-suficiente-0123"
    from app import config, db as dbm, servicios, seguridad, main
    for m in (config, dbm, seguridad, servicios, main):
        importlib.reload(m)
    with TestClient(main.app) as c:
        yield c


# Auxiliar: inicia sesión y devuelve el encabezado Authorization listo para usar
def token(cli, correo, clave):
    r = cli.post("/api/auth/login", json={"correo": correo, "clave": clave})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


# Encabezado de sesión del administrador inicial
@pytest.fixture(scope="module")
def admin(cli):
    return token(cli, "admin@rutacarmen.mx", "Admin2026!")


# Encabezado de sesión del planeador inicial
@pytest.fixture(scope="module")
def planeador(cli):
    return token(cli, "planeador@rutacarmen.mx", "Planeador2026!")


# Registra una cuenta de ciudadano y devuelve su encabezado de sesión
@pytest.fixture(scope="module")
def ciudadano(cli):
    r = cli.post("/api/auth/registro", json={"correo": "vecina@correo.mx", "nombre": "Vecina de Tila", "clave": "clave-segura-1"})
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['token']}"}


# La API responde y la red vial tiene los 757 nodos esperados
def test_salud_y_red(cli):
    s = cli.get("/api/salud").json()
    assert s["estado"] == "ok" and s["nodos"] == 757
    red = cli.get("/api/red").json()
    assert len(red["nodos"]) == 757 and len(red["aristas"]) == s["aristas"]


# Cifras del ITER 2020: Ciudad del Carmen con 191,238 habitantes, igual que la suma de los 54 AGEB
def test_ciudad_iter(cli):
    c = cli.get("/api/ciudad").json()
    assert c["cvegeo"] == "040030001" and c["poblacion"] == 191238
    assert c["validacion"]["coincide"] and abs(c["validacion"]["poblacion_ageb"] - 191238) <= 10
    assert 50 < c["pct_viviendas_sin_auto"] < 60


# Registro, correo repetido (409), contraseña mala (401) y token inválido o ausente (401)
def test_registro_y_login(cli, ciudadano):
    assert cli.get("/api/auth/yo", headers=ciudadano).json()["perfil"] == "ciudadano"
    assert cli.post("/api/auth/registro", json={"correo": "vecina@correo.mx", "nombre": "Otra", "clave": "12345678"}).status_code == 409
    assert cli.post("/api/auth/login", json={"correo": "admin@rutacarmen.mx", "clave": "mala"}).status_code == 401
    assert cli.get("/api/auth/yo", headers={"Authorization": "Bearer basura"}).status_code == 401
    assert cli.get("/api/auth/yo").status_code == 401


def test_matriz_de_permisos(cli, ciudadano, planeador):
    # ciudadano: no crea escenarios, no edita puntos, no ve usuarios
    assert cli.post("/api/escenarios", json={"nombre": "x"}, headers=ciudadano).status_code == 403
    assert cli.post("/api/puntos", json={"nombre": "x", "lat": 18.64, "lon": -91.82, "peso": 1}, headers=ciudadano).status_code == 403
    assert cli.get("/api/usuarios", headers=planeador).status_code == 403
    assert cli.post("/api/escenarios", json={"nombre": "x"}).status_code == 401


# Alta, edición, ocultar (inactivo), validación de coordenadas y baja de puntos de demanda
def test_crud_puntos(cli, admin):
    assert len(cli.get("/api/puntos").json()) == 24
    r = cli.post("/api/puntos", json={"nombre": "Punto de prueba", "lat": 18.645, "lon": -91.82, "peso": 2}, headers=admin)
    pid = r.json()["id"]
    assert cli.put(f"/api/puntos/{pid}", json={"nombre": "Punto editado", "lat": 18.646, "lon": -91.821, "peso": 3, "activo": False}, headers=admin).status_code == 200
    assert pid not in [p["id"] for p in cli.get("/api/puntos").json()]
    assert pid in [p["id"] for p in cli.get("/api/puntos?todos=true", headers=admin).json()]
    assert cli.post("/api/puntos", json={"nombre": "Fuera", "lat": 19.5, "lon": -91.82, "peso": 1}, headers=admin).status_code == 422
    assert cli.delete(f"/api/puntos/{pid}", headers=admin).status_code == 204
    assert cli.delete(f"/api/puntos/{pid}", headers=admin).status_code == 404


# Los escenarios precalculados se cargan publicados y con indicadores
def test_escenarios_semilla_publicos(cli):
    esc = cli.get("/api/escenarios").json()
    assert {e["modo"] for e in esc} == {"camiones"}
    assert all(e["publicado"] and e["indicadores"]["longitud_km"] > 0 for e in esc)


# Flujo completo: crear escenario, simular, publicar, comparar, fallas, distancia y PDF
def test_simulacion_completa(cli, planeador, ciudadano):
    r = cli.post("/api/escenarios", json={"nombre": "Prueba camiones", "modo": "camiones"}, headers=planeador)
    assert r.status_code == 202
    eid = r.json()["id"]
    e = cli.get(f"/api/escenarios/{eid}", headers=planeador).json()   # la tarea en segundo plano ya terminó
    assert e["estado"] == "terminado" and e["convergio"] and e["iteraciones"] < 500
    assert len(e["aristas"]) == e["indicadores"]["num_aristas"]
    its = cli.get(f"/api/escenarios/{eid}/iteraciones", headers=planeador).json()
    assert its[0]["it"] == 0 and its[-1]["it"] == e["iteraciones"]
    # no publicado: el ciudadano no lo ve
    assert cli.get(f"/api/escenarios/{eid}", headers=ciudadano).status_code == 404
    assert cli.patch(f"/api/escenarios/{eid}?publicado=true", headers=planeador).status_code == 200
    assert cli.get(f"/api/escenarios/{eid}", headers=ciudadano).status_code == 200
    # comparación con referencias
    comp = cli.get(f"/api/comparacion?ids=1,{eid}").json()
    tipos = [f["tipo"] for f in comp]
    assert tipos.count("escenario") == 2 and tipos.count("referencia") == 2
    # falla por zona y por aristas
    f = cli.post(f"/api/escenarios/{eid}/falla", json={"lat": 18.6455, "lon": -91.8205, "radio_m": 300, "descripcion": "prueba"}, headers=planeador)
    assert f.status_code == 200 and f.json()["aristas_cerradas"]
    assert len(cli.get(f"/api/escenarios/{eid}/fallas").json()) == 1
    assert cli.post(f"/api/escenarios/{eid}/falla", json={"aristas": [e["aristas"][0]]}).status_code == 200
    assert cli.post(f"/api/escenarios/{eid}/falla", json={"lat": 18.70, "lon": -91.70, "radio_m": 10}).status_code == 422
    # distancia (HU10)
    d = cli.get(f"/api/escenarios/{eid}/distancia?lat=18.6455&lon=-91.8205").json()
    assert d["distancia_m"] >= 0
    # reporte PDF (HU12)
    pdf = cli.get(f"/api/escenarios/{eid}/reporte.pdf", headers=planeador)
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    assert cli.delete(f"/api/escenarios/{eid}", headers=planeador).status_code == 204


# Cada parámetro fuera de rango produce un error con su nombre en el mensaje
def test_parametros_invalidos(cli, planeador):
    r = cli.post("/api/escenarios", json={"nombre": "Mal", "modo": "personalizado", "parametros": {"mu": 99}}, headers=planeador)
    assert r.status_code == 422 and "mu" in r.json()["detail"]
    r = cli.post("/api/escenarios", json={"nombre": "Mal", "parametros": {"inventado": 1}}, headers=planeador)
    assert r.status_code == 422


# Un ciudadano puede opinar sobre un escenario publicado; la valoración debe ser de 1 a 5
def test_opiniones(cli, ciudadano):
    r = cli.post("/api/escenarios/1/opiniones", json={"valoracion": 4, "texto": "Pasa cerca de mi colonia"}, headers=ciudadano)
    assert r.status_code == 201
    ops = cli.get("/api/escenarios/1/opiniones").json()
    assert ops[0]["autor"] == "Vecina de Tila"
    assert cli.post("/api/escenarios/1/opiniones", json={"valoracion": 9, "texto": "x"}, headers=ciudadano).status_code == 422


# Importación de rutas por CSV: válido, con punto fuera de la ciudad y con columnas incorrectas
def test_importar_rutas(cli, admin):
    csv_ok = "ruta,orden,lat,lon\nRuta de prueba,1,18.6400,-91.8364\nRuta de prueba,2,18.6470,-91.8186\nRuta de prueba,3,18.6517,-91.8005\n"
    r = cli.post("/api/rutas/importar", files={"archivo": ("rutas.csv", csv_ok, "text/csv")}, headers=admin)
    assert r.status_code == 201 and r.json()["importadas"] == ["Ruta de prueba"]
    rutas = cli.get("/api/rutas").json()
    assert rutas[0]["aristas"]
    comp = cli.get("/api/comparacion?ids=1").json()
    assert any(f["tipo"] == "rutas_actuales" for f in comp)
    malo = "ruta,orden,lat,lon\nX,1,19.9,-91.8\nX,2,18.64,-91.82\n"
    assert cli.post("/api/rutas/importar", files={"archivo": ("m.csv", malo, "text/csv")}, headers=admin).status_code == 422
    assert cli.post("/api/rutas/importar", files={"archivo": ("m.csv", "a,b\n1,2\n", "text/csv")}, headers=admin).status_code == 422
    assert cli.delete(f"/api/rutas/{rutas[0]['id']}", headers=admin).status_code == 204


# El admin cambia perfiles, pero no puede quitarse su propio perfil de administrador
def test_administracion_de_usuarios(cli, admin):
    us = cli.get("/api/usuarios", headers=admin).json()
    vecina = next(u for u in us if u["correo"] == "vecina@correo.mx")
    assert cli.patch(f"/api/usuarios/{vecina['id']}", json={"perfil": "planeador"}, headers=admin).json()["perfil"] == "planeador"
    yo = next(u for u in us if u["perfil"] == "administrador")
    assert cli.patch(f"/api/usuarios/{yo['id']}", json={"perfil": "ciudadano"}, headers=admin).status_code == 400


# La página de presentación solo la ve el administrador (401 sin sesión, 403 otros perfiles)
def test_presentacion_solo_administrador(cli, admin, planeador, ciudadano):
    assert cli.get("/api/presentacion").status_code == 401
    assert cli.get("/api/presentacion", headers=planeador).status_code == 403
    assert cli.get("/api/presentacion/info", headers=ciudadano).status_code == 403
    info = cli.get("/api/presentacion/info", headers=admin).json()
    assert info["disponible"] is True and info["tamano_kb"] > 100
    r = cli.get("/api/presentacion", headers=admin)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert "Consola del proyecto" in r.text and "El plan que seguimos" in r.text


# Recomendador (solo planeador/admin, ordenado por población) y asistente funcionando
def test_inteligencia_artificial(cli, planeador):
    r = cli.post("/api/auth/registro", json={"correo": "vecino.ia@correo.mx", "nombre": "Vecino", "clave": "clave-segura-2"})
    ciudadano = {"Authorization": f"Bearer {r.json()['token']}"}
    eid = next(e["id"] for e in cli.get("/api/escenarios", headers=planeador).json() if e["estado"] == "terminado")
    r = cli.get(f"/api/escenarios/{eid}/recomendaciones?k=3", headers=planeador)
    assert r.status_code == 200 and len(r.json()["sugerencias"]) == 3
    assert r.json()["sugerencias"][0]["poblacion_que_cubriria"] >= r.json()["sugerencias"][-1]["poblacion_que_cubriria"]
    assert cli.get(f"/api/escenarios/{eid}/recomendaciones", headers=ciudadano).status_code == 403
    a = cli.post(f"/api/escenarios/{eid}/asistente", json={"pregunta": "¿Qué pasa si se inunda una calle?"}, headers=planeador)
    assert a.status_code == 200 and a.json()["respuesta"]

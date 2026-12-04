"""SS7 · API REST de RutaCarmen (FastAPI). Documentación interactiva en /docs."""
# Punto de entrada del backend. Se arranca con:  uvicorn app.main:app  (desde la carpeta backend)
# Aquí se definen todas las rutas /api/... y, al final, se sirve la interfaz web ya compilada.
#
# Códigos HTTP que se usan: 200 ok, 201 creado, 202 aceptado (se procesa en segundo plano), 204 borrado,
# 400 petición inválida, 401 sin sesión, 403 sin permiso, 404 no existe, 409 conflicto, 422 datos inválidos.
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Literal  # restringe un campo a ciertos valores exactos

from fastapi import BackgroundTasks, Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field  # validación automática de los datos que llegan
from sqlalchemy import select

from . import asistente, config, reporte, servicios
from .db import (Escenario, FallaSimulada, IndicadorEscenario, IteracionEscenario, Opinion, PuntoDemanda, RutaActual,
                 Sesion, Usuario)
from .motor import fallas, indicadores, recomendador
from .seguridad import ADMIN, PERFILES, PLANEADOR, emitir_token, hash_clave, usuario_actual, usuario_opcional, verificar_clave


@asynccontextmanager
async def vida(app: FastAPI):
    # Se ejecuta una vez al arrancar el servidor (antes del yield) y otra al apagarlo (después)
    servicios.inicializar()  # crea tablas, usuarios iniciales, puntos y escenarios semilla
    servicios.red()  # carga la red vial en memoria desde el arranque
    yield


# La aplicación FastAPI
app = FastAPI(title="RutaCarmen API", version="1.1.0", lifespan=vida,
              description="Diseño de redes de transporte masivo para Ciudad del Carmen con el modelo de Physarum polycephalum.")
# Comprime con gzip las respuestas de más de 1 KB (la red vial pesa bastante)
app.add_middleware(GZipMiddleware, minimum_size=1000)
# Permite llamadas desde los dominios de ORIGENES_CORS (por ejemplo, Vite en el puerto 5173)
app.add_middleware(CORSMiddleware, allow_origins=config.ORIGENES_CORS, allow_methods=["*"], allow_headers=["*"])


# ------------------------------------------------------------------ esquemas
# Modelos Pydantic: describen el JSON que debe mandar el cliente. Si no cumple, FastAPI responde 422 solo.
class Registro(BaseModel):
    correo: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=120)  # formato algo@algo.algo
    nombre: str = Field(min_length=2, max_length=120)
    clave: str = Field(min_length=8, max_length=128)  # contraseña de al menos 8 caracteres


class Login(BaseModel):
    correo: str
    clave: str


class PuntoIn(BaseModel):
    nombre: str = Field(min_length=2, max_length=120)
    tipo: Literal["colonia", "equipamiento", "acceso"] = "colonia"
    lat: float = Field(ge=18.55, le=18.75)  # límites de Ciudad del Carmen
    lon: float = Field(ge=-91.95, le=-91.70)
    peso: float = Field(gt=0, le=1_000_000)
    fuente: str = ""
    activo: bool = True


class EscenarioIn(BaseModel):
    nombre: str = Field(min_length=2, max_length=120)
    modo: Literal["camiones", "personalizado"] = "camiones"
    parametros: dict = Field(default_factory=dict, description="mu, I0, iteraciones, dt, umbral, semilla, estrategia")


class FallaIn(BaseModel):
    # Se pueden cerrar aristas específicas, una zona circular (lat, lon, radio_m) o ambas
    aristas: list[int] = Field(default_factory=list)
    lat: float | None = None
    lon: float | None = None
    radio_m: float = Field(150, gt=0, le=2000)
    descripcion: str = ""


class OpinionIn(BaseModel):
    valoracion: int = Field(ge=1, le=5)  # de 1 a 5 estrellas
    texto: str = Field(min_length=3, max_length=1000)


class PreguntaIn(BaseModel):
    pregunta: str = Field(min_length=3, max_length=500)


class PerfilIn(BaseModel):
    perfil: Literal["ciudadano", "planeador", "administrador"]


# --- Funciones auxiliares ---
def _u(u: Usuario) -> dict:
    # Datos públicos de un usuario (nunca se devuelve el hash de la contraseña)
    return {"id": u.id, "correo": u.correo, "nombre": u.nombre, "perfil": u.perfil}


def _esc(e: Escenario, ind: IndicadorEscenario | None = None, completo: bool = False) -> dict:
    # Convierte un escenario a diccionario JSON. completo=True agrega los datos pesados (aristas, conductividad...)
    d = {"id": e.id, "nombre": e.nombre, "modo": e.modo, "estado": e.estado, "avance": e.avance, "mensaje": e.mensaje.strip(),
         "publicado": e.publicado, "creado": e.creado.isoformat() if e.creado else None, "iteraciones": e.iteraciones,
         "convergio": e.convergio, "reparada": e.reparada, "segundos": e.segundos, "parametros": e.parametros}
    if ind:
        d["indicadores"] = {k: getattr(ind, k) for k in ("longitud_km", "distancia_media_km", "tolerancia_fallas", "cobertura_pct",
                                                        "costo_relativo", "eficiencia_relativa", "num_aristas")}
    if completo:
        d.update(aristas=e.aristas, conductividad=e.conductividad, convergencia=e.convergencia,
                 nodos_demanda=e.nodos_demanda, puntos=e.puntos)
    return d


def _obtener(s, esc_id: int, u: Usuario | None) -> Escenario:
    # Busca un escenario respetando permisos: visitantes y ciudadanos solo ven los publicados.
    # Se responde 404 (y no 403) para no revelar que el escenario existe.
    e = s.get(Escenario, esc_id)
    if e is None or (not e.publicado and (u is None or u.perfil == "ciudadano")):
        raise HTTPException(404, "Escenario no encontrado")
    return e


def _terminado(e: Escenario) -> None:
    # Muchas operaciones solo tienen sentido cuando la simulación ya terminó
    if e.estado != "terminado":
        raise HTTPException(409, "El escenario aún no termina de simularse")


# ------------------------------------------------------------------ autenticación
@app.post("/api/auth/registro", tags=["usuarios"], status_code=201)
def registro(d: Registro):
    # Crea una cuenta nueva (siempre como ciudadano) y devuelve su token para entrar directamente
    with Sesion() as s:
        if s.scalar(select(Usuario).where(Usuario.correo == d.correo.lower())):
            raise HTTPException(409, "Ese correo ya está registrado")
        u = Usuario(correo=d.correo.lower(), nombre=d.nombre, clave_hash=hash_clave(d.clave), perfil="ciudadano")
        s.add(u)
        s.commit()
        return {"token": emitir_token(u), "usuario": _u(u)}


@app.post("/api/auth/login", tags=["usuarios"])
def login(d: Login):
    # Inicio de sesión: verifica correo y contraseña y devuelve un token JWT
    with Sesion() as s:
        u = s.scalar(select(Usuario).where(Usuario.correo == d.correo.lower()))
    # Mismo mensaje si el correo no existe o la clave está mal (no se revela cuál falló)
    if not u or not verificar_clave(d.clave, u.clave_hash):
        raise HTTPException(401, "Correo o contraseña incorrectos")
    return {"token": emitir_token(u), "usuario": _u(u)}


@app.get("/api/auth/yo", tags=["usuarios"])
def yo(u: Usuario = Depends(usuario_actual)):
    # Devuelve los datos del usuario dueño del token (la interfaz lo usa para saber quién está conectado)
    return _u(u)


@app.get("/api/usuarios", tags=["usuarios"])
def listar_usuarios(_: Usuario = Depends(ADMIN)):
    # Lista de todos los usuarios (solo administrador)
    with Sesion() as s:
        return [_u(u) for u in s.scalars(select(Usuario).order_by(Usuario.id))]


@app.patch("/api/usuarios/{uid}", tags=["usuarios"])
def cambiar_perfil(uid: int, d: PerfilIn, yo_: Usuario = Depends(ADMIN)):
    # Cambia el perfil de un usuario (solo administrador)
    with Sesion() as s:
        u = s.get(Usuario, uid)
        if not u:
            raise HTTPException(404, "Usuario no encontrado")
        # Protección: el administrador no puede degradarse a sí mismo (podría quedar el sistema sin admin)
        if u.id == yo_.id and d.perfil != "administrador":
            raise HTTPException(400, "No puedes quitarte tu propio perfil de administrador")
        u.perfil = d.perfil
        s.commit()
        return _u(u)


# ------------------------------------------------------------------ presentación (solo administrador)
def _presentacion_archivo():
    # Ruta del HTML de presentación, o 404 si no existe
    if not config.PRESENTACION.is_file():
        raise HTTPException(404, "La página de presentación no está instalada (docs/presentacion/rutacarmen.html)")
    return config.PRESENTACION


@app.get("/api/presentacion/info", tags=["presentación"])
def presentacion_info(_: Usuario = Depends(ADMIN)):
    """Indica si la página de presentación del proyecto está disponible, su tamaño y su fecha."""
    import datetime as _dt
    try:
        f = _presentacion_archivo()
    except HTTPException:
        return {"disponible": False}
    st = f.stat()  # información del archivo (tamaño y fecha de modificación)
    return {"disponible": True, "archivo": f.name, "tamano_kb": round(st.st_size / 1024),
            "actualizada": _dt.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="minutes")}


@app.get("/api/presentacion", tags=["presentación"], response_class=HTMLResponse)
def presentacion(_: Usuario = Depends(ADMIN)):
    """Página de presentación del proyecto (plan, archivos, sistema funcionando y consola). Solo administradores."""
    # no-store: el navegador no la guarda en caché (siempre se ve la versión más reciente)
    return HTMLResponse(_presentacion_archivo().read_text(encoding="utf-8"), headers={"Cache-Control": "no-store"})


# ------------------------------------------------------------------ red y puntos
@app.get("/api/salud", tags=["sistema"])
def salud():
    # Comprobación rápida de que el servidor funciona (la usa el HEALTHCHECK de Docker)
    r = servicios.red()
    return {"estado": "ok", "nodos": r.n, "aristas": r.m, "perfiles": PERFILES}


@app.get("/api/ciudad", tags=["red"])
def datos_ciudad():
    # Cifras de Ciudad del Carmen (INEGI ITER 2020) y su comprobación contra la base por AGEB (pública)
    c = servicios.ciudad()
    if c is None:
        raise HTTPException(404, "Falta datos/iter_campeche_2020.csv (generarlo con scripts/normalizar_iter.py)")
    return c


@app.get("/api/red", tags=["red"])
def obtener_red():
    # Red vial completa para dibujarla en el mapa (pública)
    return servicios.red_geojson()


@app.get("/api/puntos", tags=["red"])
def listar_puntos(todos: bool = False, u: Usuario | None = Depends(usuario_opcional)):
    # Puntos de demanda. Solo el administrador puede pedir también los inactivos (?todos=true)
    with Sesion() as s:
        q = select(PuntoDemanda).order_by(PuntoDemanda.id)
        if not (todos and u and u.perfil == "administrador"):
            q = q.where(PuntoDemanda.activo)
        r = servicios.red()
        # "nodo" = intersección del grafo a la que se ajusta cada punto
        return [{"id": p.id, "nombre": p.nombre, "tipo": p.tipo, "lat": p.lat, "lon": p.lon, "peso": p.peso,
                 "fuente": p.fuente, "activo": p.activo, "nodo": r.nodo_mas_cercano(p.lat, p.lon)} for p in s.scalars(q)]


@app.post("/api/puntos", tags=["red"], status_code=201)
def crear_punto(d: PuntoIn, _: Usuario = Depends(ADMIN)):
    # Alta de un punto de demanda (HU01)
    with Sesion() as s:
        p = PuntoDemanda(**d.model_dump())  # model_dump convierte el modelo Pydantic en diccionario
        s.add(p)
        s.commit()
        return {"id": p.id}


@app.put("/api/puntos/{pid}", tags=["red"])
def editar_punto(pid: int, d: PuntoIn, _: Usuario = Depends(ADMIN)):
    # Edición de un punto: se reemplazan todos sus campos
    with Sesion() as s:
        p = s.get(PuntoDemanda, pid)
        if not p:
            raise HTTPException(404, "Punto no encontrado")
        for k, v in d.model_dump().items():
            setattr(p, k, v)
        s.commit()
        return {"id": p.id}


@app.delete("/api/puntos/{pid}", tags=["red"], status_code=204)
def borrar_punto(pid: int, _: Usuario = Depends(ADMIN)):
    # Baja de un punto (los escenarios ya calculados guardan su propia copia de los puntos)
    with Sesion() as s:
        p = s.get(PuntoDemanda, pid)
        if not p:
            raise HTTPException(404, "Punto no encontrado")
        s.delete(p)
        s.commit()


@app.get("/api/rutas", tags=["red"])
def listar_rutas():
    # Rutas de camión actuales importadas (públicas)
    with Sesion() as s:
        return [{"id": r.id, "nombre": r.nombre, "puntos": r.puntos, "aristas": r.aristas, "fuente": r.fuente}
                for r in s.scalars(select(RutaActual).order_by(RutaActual.id))]


@app.post("/api/rutas/importar", tags=["red"], status_code=201)
async def importar_rutas(archivo: UploadFile = File(...), fuente: str = Query("levantamiento en campo"),
                         _: Usuario = Depends(ADMIN)):
    # Importa rutas desde un archivo CSV (HU03). utf-8-sig quita el BOM que agrega Excel al guardar
    texto = (await archivo.read()).decode("utf-8-sig")
    try:
        return {"importadas": servicios.importar_rutas_csv(texto, fuente)}
    except (ValueError, KeyError) as exc:
        raise HTTPException(422, str(exc))


@app.delete("/api/rutas/{rid}", tags=["red"], status_code=204)
def borrar_ruta(rid: int, _: Usuario = Depends(ADMIN)):
    with Sesion() as s:
        r = s.get(RutaActual, rid)
        if not r:
            raise HTTPException(404, "Ruta no encontrada")
        s.delete(r)
        s.commit()


# ------------------------------------------------------------------ escenarios
@app.post("/api/escenarios", tags=["simulación"], status_code=202)
def crear_escenario(d: EscenarioIn, tareas: BackgroundTasks, u: Usuario = Depends(PLANEADOR)):
    # Crea un escenario y lanza la simulación en segundo plano. Responde de inmediato (202) con el id;
    # la interfaz consulta después GET /api/escenarios/{id} para ver el avance.
    try:
        params = servicios.parametros_para(d.modo, d.parametros)
    except (ValueError, TypeError) as exc:
        raise HTTPException(422, str(exc))
    with Sesion() as s:
        # Se guarda una copia de los puntos activos: si después se editan, el escenario no cambia
        puntos = [{"id": p.id, "nombre": p.nombre, "lat": p.lat, "lon": p.lon, "peso": p.peso} for p in servicios.puntos_activos(s)]
        if len(puntos) < 2:
            raise HTTPException(422, "Se necesitan al menos dos puntos de demanda activos")
        e = Escenario(nombre=d.nombre, modo=d.modo, parametros=params.__dict__, puntos=puntos, creado_por=u.id)
        s.add(e)
        s.commit()
        eid = e.id
    tareas.add_task(servicios.ejecutar_escenario, eid)  # se ejecuta después de enviar la respuesta
    return {"id": eid, "estado": "pendiente"}


@app.get("/api/escenarios", tags=["simulación"])
def listar_escenarios(u: Usuario | None = Depends(usuario_opcional)):
    # Lista de escenarios con sus indicadores, del más nuevo al más viejo
    with Sesion() as s:
        # outerjoin: incluye también escenarios que aún no tienen indicadores (en ejecución)
        q = select(Escenario, IndicadorEscenario).outerjoin(IndicadorEscenario).order_by(Escenario.id.desc())
        if u is None or u.perfil == "ciudadano":
            q = q.where(Escenario.publicado)
        return [_esc(e, i) for e, i in s.execute(q)]


@app.get("/api/escenarios/{eid}", tags=["simulación"])
def ver_escenario(eid: int, u: Usuario | None = Depends(usuario_opcional)):
    # Detalle completo de un escenario (incluye aristas y conductividad para dibujar la red)
    with Sesion() as s:
        e = _obtener(s, eid, u)
        return _esc(e, s.get(IndicadorEscenario, eid), completo=True)


@app.get("/api/escenarios/{eid}/iteraciones", tags=["simulación"])
def iteraciones(eid: int, u: Usuario | None = Depends(usuario_opcional)):
    # Historial de conductividad por iteración, para la animación (HU06)
    with Sesion() as s:
        _obtener(s, eid, u)
        filas = s.scalars(select(IteracionEscenario).where(IteracionEscenario.escenario_id == eid).order_by(IteracionEscenario.iteracion))
        return [{"it": f.iteracion, "D": f.conductividad} for f in filas]


@app.patch("/api/escenarios/{eid}", tags=["simulación"])
def publicar(eid: int, publicado: bool, _: Usuario = Depends(PLANEADOR)):
    # Publica u oculta un escenario para los ciudadanos (?publicado=true / false)
    with Sesion() as s:
        e = s.get(Escenario, eid)
        if not e:
            raise HTTPException(404, "Escenario no encontrado")
        _terminado(e)
        e.publicado = publicado
        s.commit()
        return {"id": eid, "publicado": publicado}


@app.delete("/api/escenarios/{eid}", tags=["simulación"], status_code=204)
def borrar_escenario(eid: int, _: Usuario = Depends(PLANEADOR)):
    with Sesion() as s:
        e = s.get(Escenario, eid)
        if not e:
            raise HTTPException(404, "Escenario no encontrado")
        # Se borran a mano las filas hijas (las relaciones usan lazy="noload", así que el cascade no las ve cargadas)
        for modelo in (IteracionEscenario, FallaSimulada, Opinion):
            for f in s.scalars(select(modelo).where(modelo.escenario_id == eid)):
                s.delete(f)
        ind = s.get(IndicadorEscenario, eid)
        if ind:
            s.delete(ind)
        s.delete(e)
        s.commit()


@app.get("/api/comparacion", tags=["evaluación"])
def comparacion(ids: str = Query(..., description="ids separados por coma"), u: Usuario | None = Depends(usuario_opcional)):
    # Tabla comparativa (HU08): escenarios pedidos + árbol mínimo + red vial completa + rutas actuales
    r = servicios.red()
    filas, nodos = [], None
    with Sesion() as s:
        for x in ids.split(","):
            e = _obtener(s, int(x), u)
            _terminado(e)
            ind = s.get(IndicadorEscenario, e.id)
            filas.append({"tipo": "escenario", **_esc(e, ind)})
            nodos = nodos or e.nodos_demanda  # las referencias se calculan con los puntos del primer escenario
        if nodos is None:
            raise HTTPException(422, "Indica al menos un escenario")
        ref = servicios.referencias(nodos)
        # Filas de referencia (sin la lista de aristas, que es muy larga)
        for nombre, clave in (("Árbol mínimo", "arbol_minimo"), ("Red vial completa", "red_completa")):
            ind = {k: v for k, v in ref[clave].items() if k != "aristas"}
            filas.append({"tipo": "referencia", "nombre": nombre, "indicadores": {**ind, **indicadores.normalizados(ind, ref)}})
        # Si hay rutas actuales importadas, se evalúan todas juntas como una sola red
        rutas = list(s.scalars(select(RutaActual)))
        if rutas:
            todas = sorted({a for rt in rutas for a in rt.aristas})
            ind = indicadores.evaluar(r, todas, nodos)
            filas.append({"tipo": "rutas_actuales", "nombre": f"Rutas actuales capturadas ({len(rutas)})", "aristas": todas,
                          "indicadores": {**ind, **indicadores.normalizados(ind, ref)}})
    return filas


@app.post("/api/escenarios/{eid}/falla", tags=["evaluación"])
def falla(eid: int, d: FallaIn, u: Usuario | None = Depends(usuario_opcional)):
    # Simula el cierre de calles (HU09) y mide el efecto en la conectividad
    r = servicios.red()
    with Sesion() as s:
        e = _obtener(s, eid, u)
        _terminado(e)
        cerradas = set(d.aristas)
        # Si se indicó una zona inundada, se agregan las aristas dentro del radio
        if d.lat is not None and d.lon is not None:
            cerradas |= set(fallas.aristas_en_radio(r, e.aristas, d.lat, d.lon, d.radio_m))
        if not cerradas & set(e.aristas):
            raise HTTPException(422, "Ninguna arista de la red propuesta queda dentro de la zona indicada")
        res = fallas.simular_falla(r, e.aristas, e.nodos_demanda, cerradas)
        # Solo se guarda en el historial si la hizo un planeador o administrador
        if u and u.perfil != "ciudadano":
            s.add(FallaSimulada(escenario_id=eid, descripcion=d.descripcion, aristas_cerradas=res["aristas_cerradas"], resultado=res))
            s.commit()
        return res


@app.get("/api/escenarios/{eid}/fallas", tags=["evaluación"])
def fallas_guardadas(eid: int, u: Usuario | None = Depends(usuario_opcional)):
    # Historial de fallas simuladas de un escenario
    with Sesion() as s:
        _obtener(s, eid, u)
        return [{"id": f.id, "descripcion": f.descripcion, "aristas_cerradas": f.aristas_cerradas, "resultado": f.resultado,
                 "creado": f.creado.isoformat()} for f in s.scalars(select(FallaSimulada).where(FallaSimulada.escenario_id == eid))]


@app.get("/api/escenarios/{eid}/distancia", tags=["evaluación"])
def distancia(eid: int, lat: float, lon: float, u: Usuario | None = Depends(usuario_opcional)):
    # Distancia de un domicilio (clic en el mapa) a la red propuesta (HU10)
    with Sesion() as s:
        e = _obtener(s, eid, u)
        _terminado(e)
        return fallas.distancia_a_red(servicios.red(), e.aristas, lat, lon)


# ------------------------------------------------------------------ inteligencia artificial
def _recomendacion(e: Escenario, k: int) -> dict:
    # Ejecuta el k-means ponderado sobre la red del escenario
    return recomendador.recomendar(servicios.red(), e.aristas, servicios.poblacion(), k=k)


@app.get("/api/escenarios/{eid}/recomendaciones", tags=["inteligencia artificial"])
def recomendaciones(eid: int, k: int = Query(5, ge=1, le=12), u: Usuario = Depends(PLANEADOR)):
    """Recomendador de paradas: k-means ponderado por población (INEGI) sobre las esquinas a más de 500 m de la red."""
    with Sesion() as s:
        e = _obtener(s, eid, u)
        _terminado(e)
        return _recomendacion(e, k)


@app.post("/api/escenarios/{eid}/asistente", tags=["inteligencia artificial"])
def preguntar_asistente(eid: int, d: PreguntaIn, u: Usuario | None = Depends(usuario_opcional)):
    """Asistente que explica el escenario: modelo de lenguaje si hay ANTHROPIC_API_KEY; si no, explicador local."""
    # Nota: en realidad acepta NVIDIA_API_KEY, GEMINI_API_KEY o ANTHROPIC_API_KEY (ver asistente.proveedor)
    with Sesion() as s:
        e = _obtener(s, eid, u)
        _terminado(e)
        datos = _esc(e, s.get(IndicadorEscenario, eid), completo=True)
        # Las recomendaciones de paradas solo se agregan al contexto para planeador o administrador
        rec = _recomendacion(e, 3) if u is not None and u.perfil != "ciudadano" else None
    # Las cifras de la ciudad (ITER) se agregan para que el asistente pueda hablar de viviendas sin auto, etc.
    return asistente.responder(d.pregunta, asistente.contexto(datos, rec, servicios.ciudad()))


@app.get("/api/escenarios/{eid}/reporte.pdf", tags=["evaluación"])
def reporte_pdf(eid: int, u: Usuario = Depends(PLANEADOR)):
    # Descarga del reporte PDF del escenario (HU12)
    with Sesion() as s:
        e = s.get(Escenario, eid)
        if not e:
            raise HTTPException(404, "Escenario no encontrado")
        _terminado(e)
        ind = s.get(IndicadorEscenario, eid)
        ref = servicios.referencias(e.nodos_demanda)
        pdf = reporte.generar(servicios.red(), e, ind, ref)
    # attachment: el navegador lo descarga como archivo en lugar de abrirlo
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="escenario_{eid}.pdf"'})


@app.get("/api/escenarios/{eid}/opiniones", tags=["participación"])
def ver_opiniones(eid: int, u: Usuario | None = Depends(usuario_opcional)):
    # Opiniones ciudadanas de un escenario con el nombre del autor (HU11)
    with Sesion() as s:
        _obtener(s, eid, u)
        q = select(Opinion, Usuario).join(Usuario).where(Opinion.escenario_id == eid).order_by(Opinion.id.desc())
        return [{"id": o.id, "valoracion": o.valoracion, "texto": o.texto, "autor": us.nombre, "creado": o.creado.isoformat()}
                for o, us in s.execute(q)]


@app.post("/api/escenarios/{eid}/opiniones", tags=["participación"], status_code=201)
def opinar(eid: int, d: OpinionIn, u: Usuario = Depends(usuario_actual)):
    # Cualquier usuario con sesión puede opinar, pero solo sobre escenarios publicados
    with Sesion() as s:
        e = _obtener(s, eid, u)
        if not e.publicado:
            raise HTTPException(422, "Solo se puede opinar sobre escenarios publicados")
        o = Opinion(escenario_id=eid, usuario_id=u.id, **d.model_dump())
        s.add(o)
        s.commit()
        return {"id": o.id}


# ------------------------------------------------------------------ interfaz web (compilada)
# Si existe frontend/dist, el mismo servidor entrega la interfaz React (así basta con abrir localhost:8000)
if config.FRONTEND_DIST.exists():
    # Archivos JS/CSS compilados por Vite
    app.mount("/assets", StaticFiles(directory=config.FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{ruta:path}", include_in_schema=False)
    def spa(ruta: str):
        # Ruta "comodín" (va al final para no tapar las rutas /api): si el archivo existe lo entrega;
        # si no, devuelve index.html y React decide qué pantalla mostrar (aplicación de una sola página)
        archivo = config.FRONTEND_DIST / ruta
        if ruta and archivo.is_file():
            return FileResponse(archivo)
        return FileResponse(config.FRONTEND_DIST / "index.html")

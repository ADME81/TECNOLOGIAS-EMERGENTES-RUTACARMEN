"""SS6 · Persistencia (SQLAlchemy). Funciona con SQLite (local) y PostgreSQL/Supabase."""
# Define las 8 tablas de la base de datos como clases de Python (ORM). Cada clase es una tabla
# y cada atributo con mapped_column es una columna.
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

from . import config

# Opciones de conexión según la base de datos:
# - SQLite: permitir usar la conexión desde varios hilos (las simulaciones corren en segundo plano)
# - PostgreSQL: comprobar que la conexión sigue viva antes de usarla (pool_pre_ping)
_kw = {"connect_args": {"check_same_thread": False}} if config.DATABASE_URL.startswith("sqlite") else {"pool_pre_ping": True}
engine = create_engine(config.DATABASE_URL, **_kw)  # el "motor" que habla con la base de datos
# Fábrica de sesiones: "with Sesion() as s:" abre una sesión para leer/escribir.
# expire_on_commit=False: los objetos siguen usables después de hacer commit
Sesion = sessionmaker(bind=engine, expire_on_commit=False)


def ahora() -> datetime:
    # Fecha y hora actual en UTC (se usa como valor por defecto de las columnas "creado")
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    # Clase base de la que heredan todas las tablas
    pass


class Usuario(Base):
    # Tabla de cuentas de usuario
    __tablename__ = "usuarios"
    id: Mapped[int] = mapped_column(primary_key=True)
    correo: Mapped[str] = mapped_column(String(120), unique=True, index=True)  # único: no se repiten correos
    nombre: Mapped[str] = mapped_column(String(120))
    clave_hash: Mapped[str] = mapped_column(String(200))  # hash PBKDF2, nunca la contraseña real
    perfil: Mapped[str] = mapped_column(String(20), default="ciudadano")  # ciudadano | planeador | administrador
    creado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)


class PuntoDemanda(Base):
    # Lugares que la red de camión debe conectar (colonias, equipamientos, accesos)
    __tablename__ = "puntos_demanda"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120))
    tipo: Mapped[str] = mapped_column(String(30), default="colonia")
    lat: Mapped[float] = mapped_column(Float)  # latitud
    lon: Mapped[float] = mapped_column(Float)  # longitud
    peso: Mapped[float] = mapped_column(Float, default=1.0)  # población relativa (INEGI); más peso = más flujo
    fuente: Mapped[str] = mapped_column(String(200), default="")  # de dónde salieron las coordenadas
    activo: Mapped[bool] = mapped_column(Boolean, default=True)  # los inactivos no entran a la simulación


class RutaActual(Base):
    # Rutas de camión existentes, importadas por CSV, para compararlas con la red propuesta
    __tablename__ = "rutas_actuales"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120), unique=True)
    puntos: Mapped[list] = mapped_column(JSON)       # [[lat, lon], ...] en orden de recorrido
    aristas: Mapped[list] = mapped_column(JSON)      # aristas del grafo tras el ajuste
    fuente: Mapped[str] = mapped_column(String(200), default="")
    creado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)


class Escenario(Base):
    # Una simulación del moho: sus parámetros, su estado de avance y la red resultante
    __tablename__ = "escenarios"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120))
    modo: Mapped[str] = mapped_column(String(20))  # tipo de escenario (por ejemplo, red de camión o personalizado)
    parametros: Mapped[dict] = mapped_column(JSON)  # mu, I0, dt, iteraciones, etc.
    estado: Mapped[str] = mapped_column(String(20), default="pendiente")  # pendiente | ejecutando | terminado | error
    avance: Mapped[float] = mapped_column(Float, default=0.0)  # de 0 a 1, para la barra de progreso
    mensaje: Mapped[str] = mapped_column(Text, default="")  # texto de estado o del error
    publicado: Mapped[bool] = mapped_column(Boolean, default=False)  # visible para los ciudadanos
    creado_por: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    creado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)
    # --- Resultados de la simulación ---
    iteraciones: Mapped[int] = mapped_column(Integer, default=0)  # cuántas iteraciones hizo
    convergio: Mapped[bool] = mapped_column(Boolean, default=False)  # si se estabilizó antes del límite
    reparada: Mapped[bool] = mapped_column(Boolean, default=False)  # si hubo que reconectar puntos sueltos
    segundos: Mapped[float] = mapped_column(Float, default=0.0)  # tiempo de cálculo
    nodos_demanda: Mapped[list] = mapped_column(JSON, default=list)  # nodo del grafo de cada punto
    puntos: Mapped[list] = mapped_column(JSON, default=list)   # copia de los puntos usados
    aristas: Mapped[list] = mapped_column(JSON, default=list)  # tramos que forman la red final
    conductividad: Mapped[list] = mapped_column(JSON, default=list)  # grosor final de cada tramo
    convergencia: Mapped[list] = mapped_column(JSON, default=list)  # cambio por iteración (para graficar)
    # Relaciones con las tablas hijas; "delete-orphan" borra los hijos al borrar el escenario.
    # lazy="noload": no se cargan automáticamente (son pesadas), se consultan cuando hacen falta
    iteraciones_rel = relationship("IteracionEscenario", cascade="all, delete-orphan", lazy="noload")
    indicadores_rel = relationship("IndicadorEscenario", cascade="all, delete-orphan", lazy="noload")
    fallas_rel = relationship("FallaSimulada", cascade="all, delete-orphan", lazy="noload")
    opiniones_rel = relationship("Opinion", cascade="all, delete-orphan", lazy="noload")


class IteracionEscenario(Base):
    # Fotos intermedias de la conductividad, para la animación del crecimiento y la poda
    __tablename__ = "iteraciones_escenario"
    id: Mapped[int] = mapped_column(primary_key=True)
    escenario_id: Mapped[int] = mapped_column(ForeignKey("escenarios.id", ondelete="CASCADE"), index=True)
    iteracion: Mapped[int] = mapped_column(Integer)
    conductividad: Mapped[list] = mapped_column(JSON)


class IndicadorEscenario(Base):
    # Indicadores calculados de un escenario (uno por escenario: escenario_id es la llave primaria)
    __tablename__ = "indicadores_escenario"
    escenario_id: Mapped[int] = mapped_column(ForeignKey("escenarios.id", ondelete="CASCADE"), primary_key=True)
    longitud_km: Mapped[float] = mapped_column(Float)  # suma de la longitud de los tramos
    distancia_media_km: Mapped[float | None] = mapped_column(Float, nullable=True)  # distancia media entre puntos por la red
    tolerancia_fallas: Mapped[float] = mapped_column(Float)  # 0 a 1: qué tanto aguanta cerrar un tramo
    cobertura_pct: Mapped[float] = mapped_column(Float)  # % de esquinas a 500 m o menos de la red
    costo_relativo: Mapped[float | None] = mapped_column(Float, nullable=True)  # longitud comparada con el árbol mínimo
    eficiencia_relativa: Mapped[float | None] = mapped_column(Float, nullable=True)
    num_aristas: Mapped[int] = mapped_column(Integer)


class FallaSimulada(Base):
    # Resultado de cerrar tramos (por ejemplo, una zona inundada) sobre un escenario
    __tablename__ = "fallas_simuladas"
    id: Mapped[int] = mapped_column(primary_key=True)
    escenario_id: Mapped[int] = mapped_column(ForeignKey("escenarios.id", ondelete="CASCADE"), index=True)
    descripcion: Mapped[str] = mapped_column(String(200), default="")
    aristas_cerradas: Mapped[list] = mapped_column(JSON)  # tramos que quedaron cerrados
    resultado: Mapped[dict] = mapped_column(JSON)  # conectividad y aumento de distancia
    creado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)


class Opinion(Base):
    # Comentarios y calificaciones de los ciudadanos sobre escenarios publicados
    __tablename__ = "opiniones"
    id: Mapped[int] = mapped_column(primary_key=True)
    escenario_id: Mapped[int] = mapped_column(ForeignKey("escenarios.id", ondelete="CASCADE"), index=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    valoracion: Mapped[int] = mapped_column(Integer)  # calificación numérica (estrellas)
    texto: Mapped[str] = mapped_column(Text)
    creado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)


def crear_tablas() -> None:
    # Crea en la base de datos las tablas que todavía no existan (no borra datos)
    Base.metadata.create_all(engine)

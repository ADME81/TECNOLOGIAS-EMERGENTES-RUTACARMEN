"""SS6 · Autenticación (JWT) y autorización por perfil."""
# Aquí vive todo lo de seguridad: cómo se guardan las contraseñas, cómo se crean y leen los
# tokens de sesión y cómo se restringe cada ruta de la API a ciertos perfiles.
from __future__ import annotations

import hashlib  # PBKDF2 para derivar el hash de la contraseña
import hmac  # comparación en tiempo constante (evita ataques por tiempo)
import os  # os.urandom para generar la "sal"
from datetime import timedelta

import jwt  # librería PyJWT
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from . import config
from .db import Sesion, Usuario, ahora

# Los tres perfiles del sistema, de menor a mayor permiso
PERFILES = ("ciudadano", "planeador", "administrador")
_ITER = 200_000  # iteraciones de PBKDF2: más iteraciones = más lento adivinar contraseñas
# Lee el encabezado "Authorization: Bearer <token>". auto_error=False: si no viene, devuelve None en vez de error
_bearer = HTTPBearer(auto_error=False)


def hash_clave(clave: str) -> str:
    # Nunca se guarda la contraseña en texto plano: se guarda "algoritmo$iteraciones$sal$hash"
    sal = os.urandom(16)  # 16 bytes aleatorios distintos para cada usuario
    h = hashlib.pbkdf2_hmac("sha256", clave.encode(), sal, _ITER)
    return f"pbkdf2_sha256${_ITER}${sal.hex()}${h.hex()}"


def verificar_clave(clave: str, guardado: str) -> bool:
    # Separa el texto guardado en sus 4 partes; si el formato es incorrecto, la clave no es válida
    try:
        _, it, sal, h = guardado.split("$")
    except ValueError:
        return False
    # Recalcula el hash con la misma sal e iteraciones y lo compara con el guardado
    calc = hashlib.pbkdf2_hmac("sha256", clave.encode(), bytes.fromhex(sal), int(it))
    return hmac.compare_digest(calc.hex(), h)


def emitir_token(u: Usuario) -> str:
    # Contenido del token: id del usuario (sub), su perfil y la fecha de vencimiento (exp)
    datos = {"sub": str(u.id), "perfil": u.perfil, "exp": ahora() + timedelta(hours=config.JWT_HORAS)}
    # Se firma con el secreto (HS256); si alguien lo modifica, la firma deja de coincidir
    return jwt.encode(datos, config.JWT_SECRETO, algorithm="HS256")


def usuario_opcional(cred: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> Usuario | None:
    # Dependencia de FastAPI: devuelve el usuario si mandó token, o None si es un visitante anónimo
    if cred is None:
        return None
    try:
        # Verifica la firma y el vencimiento del token
        datos = jwt.decode(cred.credentials, config.JWT_SECRETO, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sesión inválida o vencida")
    # Busca al usuario en la base de datos (pudo haber sido borrado después de emitir el token)
    with Sesion() as s:
        u = s.get(Usuario, int(datos["sub"]))
    if u is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Usuario no encontrado")
    return u


def usuario_actual(u: Usuario | None = Depends(usuario_opcional)) -> Usuario:
    # Igual que la anterior, pero obliga a haber iniciado sesión (401 si no)
    if u is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Inicia sesión para continuar")
    return u


def requiere(*perfiles: str):
    # Fábrica de dependencias: requiere("administrador") crea una función que solo deja pasar a ese perfil
    def _dep(u: Usuario = Depends(usuario_actual)) -> Usuario:
        if u.perfil not in perfiles:
            # 403: sí inició sesión, pero su perfil no tiene permiso
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Tu perfil no tiene permiso para esta acción")
        return u
    return _dep


# Atajos que se usan en main.py con Depends(PLANEADOR) o Depends(ADMIN)
PLANEADOR = requiere("planeador", "administrador")  # el administrador también puede hacer lo del planeador
ADMIN = requiere("administrador")

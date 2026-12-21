from collections.abc import Callable
from typing import Any

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import NoAutorizadoError, PermisoDenegadoError
from app.core.security import decode_access_token

bearer_scheme = HTTPBearer()


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> dict[str, Any]:
    try:
        claims = decode_access_token(credentials.credentials)
    except ValueError as exc:
        raise NoAutorizadoError(str(exc)) from exc
    if not claims.get("sub"):
        raise NoAutorizadoError("El token no identifica al usuario")
    return claims


def require_permission(recurso: str, accion: str) -> Callable:
    def dependency(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
        permisos = user.get("permisos", [])
        if f"{recurso}:{accion}" not in permisos:
            raise PermisoDenegadoError()
        return user
    return dependency

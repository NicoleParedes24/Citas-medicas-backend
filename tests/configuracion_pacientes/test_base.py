from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.testclient import TestClient
from jose import jwt

from app.core import database
from app.core.dependencies import get_current_user
from app.core.exceptions import NoAutorizadoError
from app.core.security import ALGORITHM, create_access_token
from app.main import app


def usuario_de(token):
    return get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=token))


def test_rechaza_token_vencido():
    vencido = jwt.encode({"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
                         "clave-solo-para-pruebas", algorithm=ALGORITHM)
    with pytest.raises(NoAutorizadoError):
        usuario_de(vencido)


def test_rechaza_token_firmado_con_otra_clave():
    ajeno = jwt.encode({"sub": "1"}, "otra-clave", algorithm=ALGORITHM)
    with pytest.raises(NoAutorizadoError):
        usuario_de(ajeno)


def test_rechaza_token_sin_usuario():
    with pytest.raises(NoAutorizadoError, match="no identifica"):
        usuario_de(create_access_token(""))


def test_health(cliente):
    assert cliente.get("/health").json() == {"data": [{"status": "ok"}], "errors": []}


def test_error_http_con_detalle_no_textual(cliente):
    with patch("app.main.success_response", side_effect=HTTPException(418, detail={"x": 1})):
        respuesta = cliente.get("/health")
    assert respuesta.json()["errors"][0]["mensaje"] == "La solicitud no se pudo completar"


def test_la_sesion_se_cierra_al_terminar():
    with patch.object(database, "SessionLocal") as fabrica:
        generador = database.get_db()
        assert next(generador) is fabrica.return_value
        generador.close()
    fabrica.return_value.close.assert_called_once()


def test_al_arrancar_se_crean_las_tablas():
    with patch.object(database.Base.metadata, "create_all") as crear:
        with TestClient(app):
            pass
    crear.assert_called_once_with(bind=database.engine)


@pytest.mark.parametrize("metodo, ruta, codigo", [("GET", "/no-existe", 404), ("DELETE", "/health", 405)])
def test_errores_de_enrutado_usan_el_mismo_formato(cliente, metodo, ruta, codigo):
    respuesta = cliente.request(metodo, ruta)
    assert respuesta.status_code == codigo
    assert respuesta.json()["errors"][0]["codigo"] == codigo

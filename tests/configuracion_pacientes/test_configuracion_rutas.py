import pytest

from app.modules.configuracion.schemas import UsuarioCreate
from app.modules.configuracion.service import ConfiguracionService

RUTAS = [
    ("GET", "/usuarios"), ("POST", "/usuarios"), ("GET", "/usuarios/1"), ("PUT", "/usuarios/1"),
    ("PATCH", "/usuarios/1/estado"), ("PUT", "/usuarios/1/perfil"), ("GET", "/perfiles"),
    ("POST", "/perfiles"), ("PUT", "/perfiles/1/permisos"), ("GET", "/permisos"), ("POST", "/permisos"),
    ("GET", "/plan-cuentas"), ("POST", "/plan-cuentas"), ("PUT", "/plan-cuentas/1"),
]


@pytest.mark.parametrize("metodo, ruta", RUTAS)
def test_rutas_exigen_sesion(cliente, metodo, ruta):
    assert cliente.request(metodo, ruta, json={}).status_code in (401, 403)


@pytest.mark.parametrize("ruta", ["/usuarios", "/perfiles", "/permisos", "/plan-cuentas"])
def test_rechaza_sin_el_permiso(cliente, cabecera, ruta):
    assert cliente.get(ruta, headers=cabecera("pacientes:ver")).status_code == 403


def test_login_devuelve_un_token(cliente, db):
    ConfiguracionService(db).crear_usuario(
        UsuarioCreate(username="ana", password="clave-segura", email="ana@example.com"))
    respuesta = cliente.post("/auth/login", json={"username": "ana", "password": "clave-segura"})
    assert respuesta.status_code == 200
    assert respuesta.json()["data"][0]["token_type"] == "bearer"


def test_login_con_datos_incorrectos(cliente):
    respuesta = cliente.post("/auth/login", json={"username": "ana", "password": "clave-segura"})
    assert respuesta.status_code == 401
    assert respuesta.json()["data"] == []

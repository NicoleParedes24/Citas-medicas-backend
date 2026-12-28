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


def test_rutas_de_usuarios_no_exponen_la_clave(cliente, cabecera):
    permisos = cabecera("usuarios:crear", "usuarios:listar", "usuarios:ver", "usuarios:actualizar",
                        "usuarios:estado", "usuarios:asignar_perfil", "perfiles:crear")
    perfil = cliente.post("/perfiles", json={"nombre": "Admin"}, headers=permisos).json()["data"][0]
    creado = cliente.post("/usuarios", headers=permisos,
                          json={"username": "ana", "password": "clave-segura", "email": "ana@example.com"})
    assert creado.status_code == 201
    usuario = creado.json()["data"][0]
    assert set(usuario) == {"id", "perfil_id", "username", "email", "activo"}

    ruta = f"/usuarios/{usuario['id']}"
    assert cliente.get("/usuarios", headers=permisos).json()["data"] == [usuario]
    assert cliente.get(ruta, headers=permisos).json()["data"] == [usuario]
    assert cliente.put(ruta, json={"username": "anita"}, headers=permisos).json()["data"][0]["username"] == "anita"
    assert cliente.patch(f"{ruta}/estado", json={"activo": False}, headers=permisos).json()["data"][0]["activo"] is False
    asignado = cliente.put(f"{ruta}/perfil", json={"perfil_id": perfil["id"]}, headers=permisos)
    assert asignado.json()["data"][0]["perfil_id"] == perfil["id"]


def test_rutas_de_perfiles_y_permisos(cliente, cabecera):
    permisos = cabecera("perfiles:crear", "perfiles:listar", "perfiles:asignar_permisos",
                        "permisos:crear", "permisos:listar")
    perfil = cliente.post("/perfiles", json={"nombre": "Admin"}, headers=permisos)
    permiso = cliente.post("/permisos", json={"recurso": "pacientes", "accion": "ver"}, headers=permisos)
    assert (perfil.status_code, permiso.status_code) == (201, 201)
    assert cliente.get("/perfiles", headers=permisos).json()["data"] == perfil.json()["data"]
    assert cliente.get("/permisos", headers=permisos).json()["data"] == permiso.json()["data"]
    asignado = cliente.put(f"/perfiles/{perfil.json()['data'][0]['id']}/permisos", headers=permisos,
                           json={"permiso_ids": [permiso.json()["data"][0]["id"]]})
    assert asignado.status_code == 200


def test_rutas_de_plan_de_cuentas(cliente, cabecera):
    permisos = cabecera("plan-cuentas:crear", "plan-cuentas:listar", "plan-cuentas:actualizar")
    creada = cliente.post("/plan-cuentas", json={"codigo": "1", "nombre": "Caja", "tipo": "ACTIVO"}, headers=permisos)
    assert creada.status_code == 201
    cuenta = creada.json()["data"][0]
    assert cliente.get("/plan-cuentas", headers=permisos).json()["data"] == [cuenta]
    modificada = cliente.put(f"/plan-cuentas/{cuenta['id']}", json={"nombre": "Bancos"}, headers=permisos)
    assert modificada.json()["data"][0]["nombre"] == "Bancos"


def test_login_con_clave_demasiado_larga(cliente, db):
    ConfiguracionService(db).crear_usuario(
        UsuarioCreate(username="ana", password="clave-segura", email="ana@example.com"))
    respuesta = cliente.post("/auth/login", json={"username": "ana", "password": "a" * 100})
    assert respuesta.status_code == 401

import pytest

from app.modules.pacientes.models import Paciente
from app.modules.pacientes.repository import PacientesRepository


@pytest.fixture
def repo(db):
    repo = PacientesRepository(db)
    repo.guardar(Paciente(cedula="0000000001", nombres="Luis", apellidos="Zamora"))
    repo.guardar(Paciente(cedula="0000000002", nombres="Ana", apellidos="Andrade"))
    return repo


def test_lista_ordenado_por_apellido(repo):
    assert [p.apellidos for p in repo.listar()] == ["Andrade", "Zamora"]


def test_busca_por_cedula_exacta(repo):
    assert [p.nombres for p in repo.listar(cedula="0000000001")] == ["Luis"]
    assert repo.por_cedula("9999999999") is None


def test_busca_por_parte_del_apellido_sin_distinguir_mayusculas(repo):
    assert [p.apellidos for p in repo.listar(apellidos="andr")] == ["Andrade"]


@pytest.mark.parametrize("metodo, ruta", [
    ("POST", "/pacientes"), ("GET", "/pacientes"), ("GET", "/pacientes/1"), ("PUT", "/pacientes/1"),
])
def test_rutas_exigen_sesion_y_permiso(cliente, cabecera, metodo, ruta):
    cuerpo = {"cedula": "0102030405", "nombres": "Ana", "apellidos": "Paz"}
    assert cliente.request(metodo, ruta, json=cuerpo).status_code in (401, 403)
    assert cliente.request(metodo, ruta, json=cuerpo, headers=cabecera("otro:ver")).status_code == 403


def test_ruta_rechaza_cedula_invalida(cliente, cabecera):
    respuesta = cliente.post("/pacientes", headers=cabecera("pacientes:crear"),
                             json={"cedula": "123", "nombres": "Ana", "apellidos": "Paz"})
    assert respuesta.status_code == 422
    assert respuesta.json()["errors"][0]["campo"] == "cedula"


def test_ruta_de_paciente_inexistente(cliente, cabecera):
    respuesta = cliente.get("/pacientes/99", headers=cabecera("pacientes:ver"))
    assert respuesta.status_code == 404
    assert respuesta.json()["errors"][0]["mensaje"] == "Paciente no encontrado"


def test_rutas_crean_listan_consultan_y_modifican(cliente, cabecera):
    permisos = cabecera("pacientes:crear", "pacientes:listar", "pacientes:ver", "pacientes:actualizar")
    datos = {"cedula": "0102030405", "nombres": "Ana", "apellidos": "Paz",
             "datos_facturacion_tercero": {"ruc": "1790000000001", "razon_social": "Empresa"}}

    creado = cliente.post("/pacientes", json=datos, headers=permisos)
    assert creado.status_code == 201
    paciente = creado.json()["data"][0]
    assert paciente["datos_facturacion_tercero"]["razon_social"] == "Empresa"

    listado = cliente.get("/pacientes?apellidos=pa", headers=permisos)
    assert [p["cedula"] for p in listado.json()["data"]] == ["0102030405"]

    ruta = f"/pacientes/{paciente['id']}"
    assert cliente.get(ruta, headers=permisos).json()["data"][0]["nombres"] == "Ana"
    modificado = cliente.put(ruta, json={"telefono": "099"}, headers=permisos)
    assert modificado.status_code == 200
    assert modificado.json()["data"][0]["telefono"] == "099"

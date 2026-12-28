import pytest
from pydantic import ValidationError

from app.core.exceptions import ConflictoError, NoEncontradoError
from app.core.security import verify_password
from app.modules.configuracion.schemas import PerfilCreate, UsuarioCreate, UsuarioUpdate
from app.modules.configuracion.service import ConfiguracionService


def datos(nombre="ana", **cambios):
    return UsuarioCreate(**{"username": nombre, "password": "clave-segura",
                            "email": f"{nombre}@example.com", **cambios})


@pytest.fixture
def servicio(db):
    return ConfiguracionService(db)


def test_guarda_la_clave_cifrada(servicio):
    usuario = servicio.crear_usuario(datos())
    assert usuario.password_hash != "clave-segura"
    assert verify_password("clave-segura", usuario.password_hash)
    assert usuario.activo is True


def test_rechaza_clave_corta():
    with pytest.raises(ValidationError):
        datos(password="1234567")


@pytest.mark.parametrize("cambios, campo", [
    ({"email": "otro@example.com"}, "username"),
    ({"username": "otro"}, "email"),
])
def test_no_repite_usuario_ni_correo(servicio, cambios, campo):
    servicio.crear_usuario(datos())
    with pytest.raises(ConflictoError) as error:
        servicio.crear_usuario(datos(**cambios))
    assert error.value.campo == campo


def test_no_crea_con_un_perfil_inexistente(servicio):
    with pytest.raises(NoEncontradoError):
        servicio.crear_usuario(datos(perfil_id=99))
    assert servicio.listar_usuarios() == []


def test_actualiza_datos_y_clave(servicio):
    usuario = servicio.crear_usuario(datos())
    servicio.actualizar_usuario(usuario.id, UsuarioUpdate(username="anita", email="anita@example.com",
                                                          password="nueva-clave"))
    assert (usuario.username, usuario.email) == ("anita", "anita@example.com")
    assert verify_password("nueva-clave", usuario.password_hash)


@pytest.mark.parametrize("cambios", [{"username": "beto"}, {"email": "beto@example.com"}])
def test_no_actualiza_con_datos_de_otro_usuario(servicio, cambios):
    usuario = servicio.crear_usuario(datos())
    servicio.crear_usuario(datos("beto"))
    with pytest.raises(ConflictoError):
        servicio.actualizar_usuario(usuario.id, UsuarioUpdate(**cambios))


def test_cambia_estado_y_asigna_perfil(servicio):
    usuario = servicio.crear_usuario(datos())
    perfil = servicio.crear_perfil(PerfilCreate(nombre="Admin"))
    assert servicio.cambiar_estado(usuario.id, False).activo is False
    assert servicio.asignar_perfil(usuario.id, perfil.id).perfil_id == perfil.id
    with pytest.raises(NoEncontradoError):
        servicio.asignar_perfil(usuario.id, 99)


def test_usuario_inexistente(servicio):
    with pytest.raises(NoEncontradoError):
        servicio.ver_usuario(99)


@pytest.mark.parametrize("clave", ["a" * 73, "ñ" * 37])
def test_rechaza_clave_de_mas_de_72_bytes(clave):
    with pytest.raises(ValidationError):
        datos(password=clave)
    with pytest.raises(ValidationError):
        UsuarioUpdate(password=clave)


def test_acepta_clave_de_72_bytes(servicio):
    usuario = servicio.crear_usuario(datos(password="a" * 72))
    assert verify_password("a" * 72, usuario.password_hash)


@pytest.mark.parametrize("campo", ["username", "email"])
def test_no_permite_vaciar_un_campo_obligatorio(campo):
    with pytest.raises(ValidationError):
        UsuarioUpdate(**{campo: None})

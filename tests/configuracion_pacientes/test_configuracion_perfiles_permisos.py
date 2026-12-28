import pytest

from app.core.exceptions import ConflictoError, NoEncontradoError
from app.modules.configuracion.schemas import PerfilCreate, PermisoCreate
from app.modules.configuracion.service import ConfiguracionService


@pytest.fixture
def servicio(db):
    return ConfiguracionService(db)


def test_no_repite_perfiles(servicio):
    servicio.crear_perfil(PerfilCreate(nombre="Admin"))
    with pytest.raises(ConflictoError):
        servicio.crear_perfil(PerfilCreate(nombre="Admin"))
    assert [p.nombre for p in servicio.listar_perfiles()] == ["Admin"]


def test_no_repite_permisos(servicio):
    permiso = PermisoCreate(recurso="pacientes", accion="ver")
    servicio.crear_permiso(permiso)
    with pytest.raises(ConflictoError):
        servicio.crear_permiso(permiso)
    assert len(servicio.listar_permisos()) == 1


def test_asigna_permisos_sin_duplicar(servicio):
    perfil = servicio.crear_perfil(PerfilCreate(nombre="Admin"))
    permiso = servicio.crear_permiso(PermisoCreate(recurso="pacientes", accion="ver"))
    actualizado = servicio.asignar_permisos(perfil.id, [permiso.id, permiso.id])
    assert actualizado.permisos == [permiso]
    assert servicio.asignar_permisos(perfil.id, []).permisos == []


def test_falla_si_un_permiso_no_existe(servicio):
    perfil = servicio.crear_perfil(PerfilCreate(nombre="Admin"))
    with pytest.raises(NoEncontradoError):
        servicio.asignar_permisos(perfil.id, [99])


def test_falla_si_el_perfil_no_existe(servicio):
    with pytest.raises(NoEncontradoError):
        servicio.asignar_permisos(99, [])

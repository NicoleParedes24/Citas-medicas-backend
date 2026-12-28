import pytest
from pydantic import ValidationError

from app.core.exceptions import ConflictoError, NoEncontradoError
from app.modules.configuracion.schemas import PlanCuentaCreate, PlanCuentaUpdate
from app.modules.configuracion.service import ConfiguracionService


@pytest.fixture
def servicio(db):
    return ConfiguracionService(db)


def cuenta(codigo):
    return PlanCuentaCreate(codigo=codigo, nombre="Caja", tipo="ACTIVO")


def test_lista_ordenado_por_codigo(servicio):
    servicio.crear_plan_cuenta(cuenta("2"))
    servicio.crear_plan_cuenta(cuenta("1"))
    assert [c.codigo for c in servicio.listar_plan_cuentas()] == ["1", "2"]


def test_no_repite_el_codigo(servicio):
    servicio.crear_plan_cuenta(cuenta("1"))
    with pytest.raises(ConflictoError) as error:
        servicio.crear_plan_cuenta(cuenta("1"))
    assert error.value.campo == "codigo"


def test_actualiza_solo_lo_enviado(servicio):
    creada = servicio.crear_plan_cuenta(cuenta("1"))
    actualizada = servicio.actualizar_plan_cuenta(creada.id, PlanCuentaUpdate(nombre="Bancos"))
    assert (actualizada.nombre, actualizada.tipo, actualizada.es_imputable) == ("Bancos", "ACTIVO", True)


def test_cuenta_inexistente(servicio):
    with pytest.raises(NoEncontradoError):
        servicio.actualizar_plan_cuenta(99, PlanCuentaUpdate(nombre="Bancos"))


@pytest.mark.parametrize("campo", ["nombre", "tipo", "es_imputable"])
def test_no_permite_vaciar_un_campo_obligatorio(campo):
    with pytest.raises(ValidationError):
        PlanCuentaUpdate(**{campo: None})

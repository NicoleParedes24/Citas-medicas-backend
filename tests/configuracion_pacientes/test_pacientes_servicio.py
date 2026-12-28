from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import ConflictoError, NoEncontradoError
from app.modules.pacientes.models import DatosFacturacionTercero, Paciente
from app.modules.pacientes.schemas import PacienteCreate, PacienteUpdate
from app.modules.pacientes.service import PacientesService

DATOS = {"cedula": "0102030405", "nombres": "Ana", "apellidos": "Paz"}
TERCERO = {"ruc": "1790000000001", "razon_social": "Empresa"}


@pytest.fixture
def servicio():
    servicio = PacientesService(MagicMock())
    servicio.repo = MagicMock()
    servicio.repo.guardar.side_effect = lambda paciente: paciente
    return servicio


def test_no_registra_una_cedula_repetida(servicio):
    servicio.repo.por_cedula.return_value = Paciente(**DATOS)
    with pytest.raises(ConflictoError) as error:
        servicio.crear(PacienteCreate(**DATOS))
    assert (error.value.codigo, error.value.campo) == (409, "cedula")
    servicio.repo.guardar.assert_not_called()


def test_choque_al_guardar_deshace_la_transaccion(servicio):
    servicio.repo.por_cedula.return_value = None
    servicio.repo.guardar.side_effect = IntegrityError("insert", {}, Exception("unico"))
    with pytest.raises(ConflictoError):
        servicio.crear(PacienteCreate(**DATOS))
    servicio.db.rollback.assert_called_once()


@pytest.mark.parametrize("tercero", [None, TERCERO])
def test_crea_paciente_con_y_sin_tercero(servicio, tercero):
    servicio.repo.por_cedula.return_value = None
    paciente = servicio.crear(PacienteCreate(**DATOS, datos_facturacion_tercero=tercero))
    assert paciente.cedula == DATOS["cedula"]
    assert (paciente.datos_facturacion_tercero is None) == (tercero is None)
    servicio.repo.guardar.assert_called_once_with(paciente)


def test_listar_entrega_los_filtros_al_repositorio(servicio):
    servicio.listar("0102030405", "Paz")
    servicio.repo.listar.assert_called_once_with("0102030405", "Paz")


def test_paciente_inexistente(servicio):
    servicio.repo.get.return_value = None
    with pytest.raises(NoEncontradoError):
        servicio.ver(99)


def test_actualizar_no_borra_lo_que_no_se_envia(servicio):
    servicio.repo.get.return_value = Paciente(**DATOS, datos_facturacion_tercero=DatosFacturacionTercero(**TERCERO))
    paciente = servicio.actualizar(1, PacienteUpdate(telefono="099"))
    assert (paciente.telefono, paciente.nombres) == ("099", "Ana")
    assert paciente.datos_facturacion_tercero.ruc == TERCERO["ruc"]


def test_actualizar_agrega_el_tercero(servicio):
    servicio.repo.get.return_value = Paciente(**DATOS)
    paciente = servicio.actualizar(1, PacienteUpdate(datos_facturacion_tercero=TERCERO))
    assert paciente.datos_facturacion_tercero.razon_social == "Empresa"


def test_actualizar_modifica_el_tercero_existente(servicio):
    anterior = DatosFacturacionTercero(**TERCERO)
    servicio.repo.get.return_value = Paciente(**DATOS, datos_facturacion_tercero=anterior)
    paciente = servicio.actualizar(1, PacienteUpdate(datos_facturacion_tercero={**TERCERO, "razon_social": "Otra"}))
    assert paciente.datos_facturacion_tercero is anterior
    assert anterior.razon_social == "Otra"


def test_actualizar_quita_el_tercero(servicio):
    servicio.repo.get.return_value = Paciente(**DATOS, datos_facturacion_tercero=DatosFacturacionTercero(**TERCERO))
    paciente = servicio.actualizar(1, PacienteUpdate(datos_facturacion_tercero=None))
    assert paciente.datos_facturacion_tercero is None

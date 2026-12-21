import pytest
from pydantic import ValidationError

from app.modules.pacientes.schemas import PacienteCreate


def test_acepta_cedula_de_diez_digitos():
    paciente = PacienteCreate(cedula="0123456789", nombres="Ana", apellidos="Pérez")
    assert paciente.cedula == "0123456789"


@pytest.mark.parametrize("cedula", ["123", "123456789A", "12345678901"])
def test_rechaza_cedula_con_formato_invalido(cedula: str):
    with pytest.raises(ValidationError):
        PacienteCreate(cedula=cedula, nombres="Ana", apellidos="Pérez")


def test_tercero_para_facturacion_es_opcional():
    paciente = PacienteCreate(cedula="0123456789", nombres="Ana", apellidos="Pérez")
    assert paciente.datos_facturacion_tercero is None

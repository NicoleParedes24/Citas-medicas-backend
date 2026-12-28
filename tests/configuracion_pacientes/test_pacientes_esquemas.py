import pytest
from pydantic import ValidationError

from app.modules.pacientes.schemas import PacienteCreate, PacienteUpdate

BASE = {"cedula": "0102030405", "nombres": "Ana", "apellidos": "Paz"}


@pytest.mark.parametrize("cambios", [
    {"cedula": "010203040"},
    {"cedula": "01020304056"},
    {"cedula": "01020A0405"},
    {"nombres": ""},
    {"apellidos": "x" * 121},
    {"email": "correo-sin-arroba"},
    {"datos_facturacion_tercero": {"ruc": "", "razon_social": "Empresa"}},
])
def test_rechaza_datos_invalidos(cambios):
    with pytest.raises(ValidationError):
        PacienteCreate(**{**BASE, **cambios})


def test_acepta_datos_de_facturacion_de_un_tercero():
    paciente = PacienteCreate(**BASE, datos_facturacion_tercero={"ruc": "1790000000001", "razon_social": "Empresa"})
    assert paciente.datos_facturacion_tercero.razon_social == "Empresa"


def test_actualizacion_solo_registra_los_campos_enviados():
    assert PacienteUpdate(telefono="099").model_dump(exclude_unset=True) == {"telefono": "099"}


@pytest.mark.parametrize("campo", ["nombres", "apellidos"])
def test_no_permite_vaciar_un_campo_obligatorio(campo):
    with pytest.raises(ValidationError):
        PacienteUpdate(**{campo: None})

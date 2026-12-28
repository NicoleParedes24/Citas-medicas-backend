import re
from datetime import date

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class DatosFacturacionTerceroInput(BaseModel):
    ruc: str = Field(min_length=1, max_length=20)
    razon_social: str = Field(min_length=1, max_length=200)
    direccion: str | None = Field(default=None, max_length=255)
    telefono: str | None = Field(default=None, max_length=30)
    email: EmailStr | None = None


class PacienteCreate(BaseModel):
    cedula: str
    nombres: str = Field(min_length=1, max_length=120)
    apellidos: str = Field(min_length=1, max_length=120)
    fecha_nacimiento: date | None = None
    sexo: str | None = Field(default=None, max_length=30)
    telefono: str | None = Field(default=None, max_length=30)
    email: EmailStr | None = None
    direccion: str | None = Field(default=None, max_length=255)
    datos_facturacion_tercero: DatosFacturacionTerceroInput | None = None

    @field_validator("cedula")
    @classmethod
    def validar_cedula(cls, value: str) -> str:
        if not re.fullmatch(r"\d{10}", value):
            raise ValueError("La cédula debe contener exactamente 10 dígitos numéricos")
        return value


class PacienteUpdate(BaseModel):
    nombres: str | None = Field(default=None, min_length=1, max_length=120)
    apellidos: str | None = Field(default=None, min_length=1, max_length=120)
    fecha_nacimiento: date | None = None
    sexo: str | None = Field(default=None, max_length=30)
    telefono: str | None = Field(default=None, max_length=30)
    email: EmailStr | None = None
    direccion: str | None = Field(default=None, max_length=255)
    datos_facturacion_tercero: DatosFacturacionTerceroInput | None = None

    @field_validator("nombres", "apellidos")
    @classmethod
    def no_admite_null(cls, value):
        # Se puede omitir el campo, pero no vaciarlo: la base lo exige.
        if value is None:
            raise ValueError("El campo no puede ser null")
        return value


class DatosFacturacionTerceroResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ruc: str
    razon_social: str
    direccion: str | None
    telefono: str | None
    email: str | None


class PacienteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    datos_facturacion_tercero_id: int | None
    cedula: str
    nombres: str
    apellidos: str
    fecha_nacimiento: date | None
    sexo: str | None
    telefono: str | None
    email: str | None
    direccion: str | None
    datos_facturacion_tercero: DatosFacturacionTerceroResponse | None

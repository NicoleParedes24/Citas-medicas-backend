import re
import unicodedata
from datetime import time

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

DIAS_SEMANA = {"LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES", "SABADO", "DOMINGO"}


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


def _validar_cedula(value: str) -> str:
    if not re.fullmatch(r"\d{10}", value):
        raise ValueError("La cédula debe contener exactamente 10 dígitos numéricos")
    return value


def _normalizar_dia_semana(value: str) -> str:
    sin_tildes = "".join(
        caracter
        for caracter in unicodedata.normalize("NFD", value.strip())
        if unicodedata.category(caracter) != "Mn"
    )
    dia = sin_tildes.upper()
    if dia not in DIAS_SEMANA:
        raise ValueError("El día de la semana debe ser LUNES, MARTES, MIERCOLES, JUEVES, VIERNES, SABADO o DOMINGO")
    return dia


class EspecialidadCreate(BaseModel):
    nombre: str = Field(min_length=2, max_length=120)
    descripcion: str | None = Field(default=None, max_length=255)

    @field_validator("nombre")
    @classmethod
    def limpiar_nombre(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("El nombre de la especialidad es demasiado corto")
        return value


class EspecialidadResponse(ORMModel):
    id: int
    nombre: str
    descripcion: str | None


class ColaboradorCreate(BaseModel):
    cedula: str
    nombres: str = Field(min_length=1, max_length=120)
    apellidos: str = Field(min_length=1, max_length=120)
    tipo: str = Field(default="MEDICO", min_length=2, max_length=30)
    especialidad_id: int | None = Field(default=None, gt=0)
    telefono: str | None = Field(default=None, max_length=30)
    email: EmailStr | None = None
    direccion: str | None = Field(default=None, max_length=255)
    activo: bool = True

    @field_validator("cedula")
    @classmethod
    def validar_cedula(cls, value: str) -> str:
        return _validar_cedula(value)

    @field_validator("nombres", "apellidos")
    @classmethod
    def limpiar_nombres(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("El nombre no puede estar vacío")
        return value

    @field_validator("tipo")
    @classmethod
    def normalizar_tipo(cls, value: str) -> str:
        value = value.strip().upper()
        if len(value) < 2:
            raise ValueError("El tipo de colaborador no es válido")
        return value


class ColaboradorUpdate(BaseModel):
    nombres: str | None = Field(default=None, min_length=1, max_length=120)
    apellidos: str | None = Field(default=None, min_length=1, max_length=120)
    tipo: str | None = Field(default=None, min_length=2, max_length=30)
    especialidad_id: int | None = Field(default=None, gt=0)
    telefono: str | None = Field(default=None, max_length=30)
    email: EmailStr | None = None
    direccion: str | None = Field(default=None, max_length=255)
    activo: bool | None = None

    @field_validator("nombres", "apellidos")
    @classmethod
    def limpiar_nombres(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("El nombre no puede estar vacío")
        return value

    @field_validator("tipo")
    @classmethod
    def normalizar_tipo(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip().upper()
            if len(value) < 2:
                raise ValueError("El tipo de colaborador no es válido")
        return value


class HorarioCreate(BaseModel):
    dia_semana: str
    hora_inicio: time
    hora_fin: time

    @field_validator("dia_semana")
    @classmethod
    def validar_dia(cls, value: str) -> str:
        return _normalizar_dia_semana(value)

    @model_validator(mode="after")
    def validar_rango_horario(self) -> "HorarioCreate":
        if self.hora_inicio >= self.hora_fin:
            raise ValueError("La hora de inicio debe ser menor que la hora de fin")
        return self


class HorarioResponse(ORMModel):
    id: int
    colaborador_id: int
    dia_semana: str
    hora_inicio: time
    hora_fin: time


class ColaboradorResponse(ORMModel):
    id: int
    cedula: str
    nombres: str
    apellidos: str
    tipo: str
    especialidad_id: int | None
    telefono: str | None
    email: str | None
    direccion: str | None
    activo: bool
    especialidad: EspecialidadResponse | None = None
    horarios: list[HorarioResponse] = Field(default_factory=list)

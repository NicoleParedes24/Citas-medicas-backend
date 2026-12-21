from datetime import date, time

from pydantic import BaseModel, Field

from app.modules.citas.models import EstadoCita


class CitaCreate(BaseModel):
    paciente_id: int
    colaborador_id: int
    fecha: date
    hora_inicio: time
    hora_fin: time
    motivo: str | None = Field(default=None, max_length=255)


class CitaReprogramar(BaseModel):
    fecha: date
    hora_inicio: time
    hora_fin: time


class CitaCancelar(BaseModel):
    motivo_cancelacion: str = Field(..., min_length=3)


class CitaResponse(BaseModel):
    id: int
    paciente_id: int
    colaborador_id: int
    fecha: date
    hora_inicio: time
    hora_fin: time
    motivo: str | None = None
    estado: EstadoCita
    motivo_cancelacion: str | None = None

    model_config = {"from_attributes": True}
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.consultas.models import EstadoConsulta


# ---------- Prescripcion ----------

class PrescripcionCreate(BaseModel):
    medicamento: str = Field(min_length=1, max_length=255)
    dosis: str | None = Field(default=None, max_length=100)
    duracion: str | None = Field(default=None, max_length=100)
    instrucciones: str | None = None


class PrescripcionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    consulta_id: int
    medicamento: str
    dosis: str | None
    duracion: str | None
    instrucciones: str | None


# ---------- OrdenExamen ----------

class OrdenExamenCreate(BaseModel):
    tipo_examen: str = Field(min_length=1, max_length=255)
    descripcion: str | None = None


class OrdenExamenResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    consulta_id: int
    tipo_examen: str
    descripcion: str | None


# ---------- Consulta ----------

class ConsultaCreate(BaseModel):
    cita_id: int
    motivo: str | None = Field(default=None, max_length=255)


class ConsultaUpdate(BaseModel):
    anamnesis: str | None = None
    diagnostico: str | None = None
    tratamiento: str | None = None
    motivo: str | None = Field(default=None, max_length=255)


class ConsultaFinalizar(BaseModel):
    anamnesis: str | None = None
    diagnostico: str | None = None
    tratamiento: str | None = None


class ConsultaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cita_id: int
    paciente_id: int
    colaborador_id: int
    estado: EstadoConsulta
    motivo: str | None
    anamnesis: str | None
    diagnostico: str | None
    tratamiento: str | None
    fecha_inicio: datetime
    fecha_fin: datetime | None
    prescripciones: list[PrescripcionResponse] = []
    ordenes_examen: list[OrdenExamenResponse] = []


# ---------- Historia clínica ----------

class HistoriaClinicaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    paciente_id: int
    consultas: list[ConsultaResponse] = []

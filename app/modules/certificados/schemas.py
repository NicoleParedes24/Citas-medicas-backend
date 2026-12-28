from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CertificadoCreate(BaseModel):
    tipo: str = Field(min_length=1, max_length=100)
    descripcion: str | None = None


class CertificadoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    consulta_id: int
    tipo: str
    descripcion: str | None
    contenido_pdf: str | None
    fecha_emision: datetime

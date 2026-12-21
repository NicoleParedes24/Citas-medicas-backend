from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ComprobanteResumenItem(BaseModel):
    id: int
    numero: str
    tipo: str
    fecha_emision: datetime
    paciente_id: int
    forma_pago: str
    subtotal: Decimal
    iva: Decimal
    total: Decimal
    estado: str


class ResumenComprobantesResponse(BaseModel):
    desde: date
    hasta: date
    total_comprobantes: int
    subtotal: Decimal
    iva: Decimal
    total: Decimal
    comprobantes: list[ComprobanteResumenItem] = Field(default_factory=list)

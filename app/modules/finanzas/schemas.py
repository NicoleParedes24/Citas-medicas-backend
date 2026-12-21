from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CajaAbrirRequest(BaseModel):
    saldo_inicial: Decimal = Field(ge=Decimal("0.00"))
    observaciones: str | None = Field(default=None, max_length=255)


class CajaCerrarRequest(BaseModel):
    observaciones: str | None = Field(default=None, max_length=255)


class CajaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usuario_apertura_id: int
    usuario_cierre_id: int | None
    fecha_apertura: datetime
    fecha_cierre: datetime | None
    saldo_inicial: Decimal
    saldo_actual: Decimal
    saldo_cierre: Decimal | None
    estado: str
    observaciones: str | None


class MovimientoCajaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    caja_id: int
    tipo: str
    concepto: str
    monto: Decimal
    saldo_posterior: Decimal
    fecha: datetime
    comprobante_id: int | None
    usuario_id: int


class DetalleComprobanteInput(BaseModel):
    descripcion: str = Field(min_length=1, max_length=255)
    cantidad: int = Field(gt=0)
    precio_unitario: Decimal = Field(gt=Decimal("0.00"))
    grava_iva: bool = True


class ComprobanteCreate(BaseModel):
    paciente_id: int = Field(gt=0)
    tipo: Literal["FACTURA", "NOTA_VENTA", "RECIBO"] = "FACTURA"
    forma_pago: Literal["EFECTIVO", "TARJETA", "TRANSFERENCIA"] = "EFECTIVO"
    usar_datos_tercero: bool = False
    consulta_id: int | None = Field(default=None, gt=0)
    detalles: list[DetalleComprobanteInput] = Field(min_length=1)


class DetalleComprobanteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    descripcion: str
    cantidad: int
    precio_unitario: Decimal
    grava_iva: bool
    subtotal_linea: Decimal


class PartidaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    plan_cuenta_id: int
    descripcion: str | None
    debe: Decimal
    haber: Decimal


class AsientoContableResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    numero: str
    fecha: datetime
    descripcion: str
    comprobante_id: int | None
    movimiento_caja_id: int | None
    total_debe: Decimal
    total_haber: Decimal
    usuario_id: int
    partidas: list[PartidaResponse] = Field(default_factory=list)


class ComprobanteResumenResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    numero: str
    tipo: str
    fecha_emision: datetime
    paciente_id: int
    datos_facturacion_tercero_id: int | None
    caja_id: int
    consulta_id: int | None
    forma_pago: str
    subtotal: Decimal
    iva: Decimal
    total: Decimal
    estado: str
    usuario_id: int


class ComprobanteDetalleResponse(ComprobanteResumenResponse):
    detalles: list[DetalleComprobanteResponse] = Field(default_factory=list)
    asiento: AsientoContableResponse | None = None


class EgresoCreate(BaseModel):
    concepto: str = Field(min_length=1, max_length=255)
    monto: Decimal = Field(gt=Decimal("0.00"))
    cuenta_gasto_id: int | None = Field(default=None, gt=0)


class EgresoResponse(BaseModel):
    movimiento: MovimientoCajaResponse
    asiento: AsientoContableResponse
    saldo_caja_actual: Decimal

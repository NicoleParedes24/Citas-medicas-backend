from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

ZONA_ECUADOR = timezone(timedelta(hours=-5))


def _ahora_utc() -> datetime:
    return datetime.now(ZONA_ECUADOR)


class Caja(Base):
    __tablename__ = "caja"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario_apertura_id: Mapped[int] = mapped_column(ForeignKey("usuario.id"), nullable=False)
    usuario_cierre_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"), nullable=True)
    fecha_apertura: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_ahora_utc, nullable=False)
    fecha_cierre: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    saldo_inicial: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    saldo_actual: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    saldo_cierre: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    estado: Mapped[str] = mapped_column(String(20), default="ABIERTA", index=True, nullable=False)
    observaciones: Mapped[str | None] = mapped_column(String(255), nullable=True)

    movimientos: Mapped[list["MovimientoCaja"]] = relationship(
        back_populates="caja",
        order_by="MovimientoCaja.fecha, MovimientoCaja.id",
    )
    comprobantes: Mapped[list["Comprobante"]] = relationship(back_populates="caja")


class Comprobante(Base):
    __tablename__ = "comprobante"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    numero: Mapped[str] = mapped_column(String(30), unique=True, index=True, nullable=False)
    tipo: Mapped[str] = mapped_column(String(20), default="FACTURA", nullable=False)
    fecha_emision: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_ahora_utc, index=True, nullable=False
    )
    paciente_id: Mapped[int] = mapped_column(ForeignKey("paciente.id"), nullable=False)
    datos_facturacion_tercero_id: Mapped[int | None] = mapped_column(
        ForeignKey("datos_facturacion_tercero.id", ondelete="SET NULL"), nullable=True
    )
    caja_id: Mapped[int] = mapped_column(ForeignKey("caja.id"), nullable=False)
    consulta_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    forma_pago: Mapped[str] = mapped_column(String(30), default="EFECTIVO", nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    iva: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    estado: Mapped[str] = mapped_column(String(20), default="EMITIDO", nullable=False)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuario.id"), nullable=False)

    caja: Mapped[Caja] = relationship(back_populates="comprobantes")
    detalles: Mapped[list["DetalleComprobante"]] = relationship(
        back_populates="comprobante",
        cascade="all, delete-orphan",
    )
    movimiento: Mapped["MovimientoCaja | None"] = relationship(
        back_populates="comprobante",
        uselist=False,
    )
    asiento: Mapped["AsientoContable | None"] = relationship(
        back_populates="comprobante",
        uselist=False,
    )


class DetalleComprobante(Base):
    __tablename__ = "detalle_comprobante"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    comprobante_id: Mapped[int] = mapped_column(
        ForeignKey("comprobante.id", ondelete="CASCADE"), nullable=False
    )
    descripcion: Mapped[str] = mapped_column(String(255), nullable=False)
    cantidad: Mapped[int] = mapped_column(Integer, nullable=False)
    precio_unitario: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    grava_iva: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    subtotal_linea: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    comprobante: Mapped[Comprobante] = relationship(back_populates="detalles")


class MovimientoCaja(Base):
    __tablename__ = "movimiento_caja"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    caja_id: Mapped[int] = mapped_column(ForeignKey("caja.id"), index=True, nullable=False)
    tipo: Mapped[str] = mapped_column(String(20), nullable=False)  # INGRESO | EGRESO
    concepto: Mapped[str] = mapped_column(String(255), nullable=False)
    monto: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    saldo_posterior: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_ahora_utc, nullable=False)
    comprobante_id: Mapped[int | None] = mapped_column(ForeignKey("comprobante.id"), nullable=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuario.id"), nullable=False)

    caja: Mapped[Caja] = relationship(back_populates="movimientos")
    comprobante: Mapped[Comprobante | None] = relationship(back_populates="movimiento")
    asiento: Mapped["AsientoContable | None"] = relationship(
        back_populates="movimiento_caja",
        uselist=False,
    )


class AsientoContable(Base):
    __tablename__ = "asiento_contable"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    numero: Mapped[str] = mapped_column(String(30), unique=True, index=True, nullable=False)
    fecha: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_ahora_utc, index=True, nullable=False
    )
    descripcion: Mapped[str] = mapped_column(String(255), nullable=False)
    comprobante_id: Mapped[int | None] = mapped_column(ForeignKey("comprobante.id"), nullable=True)
    movimiento_caja_id: Mapped[int | None] = mapped_column(ForeignKey("movimiento_caja.id"), nullable=True)
    total_debe: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    total_haber: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuario.id"), nullable=False)

    comprobante: Mapped[Comprobante | None] = relationship(back_populates="asiento")
    movimiento_caja: Mapped[MovimientoCaja | None] = relationship(back_populates="asiento")
    partidas: Mapped[list["Partida"]] = relationship(
        back_populates="asiento",
        cascade="all, delete-orphan",
    )


class Partida(Base):
    __tablename__ = "partida"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    asiento_contable_id: Mapped[int] = mapped_column(
        ForeignKey("asiento_contable.id", ondelete="CASCADE"), nullable=False
    )
    plan_cuenta_id: Mapped[int] = mapped_column(ForeignKey("plan_cuenta.id"), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(String(255), nullable=True)
    debe: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    haber: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)

    asiento: Mapped[AsientoContable] = relationship(back_populates="partidas")

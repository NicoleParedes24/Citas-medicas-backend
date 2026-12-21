from datetime import date, datetime, time

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.modules.finanzas.models import (
    ZONA_ECUADOR,
    AsientoContable,
    Caja,
    Comprobante,
    MovimientoCaja,
)


class FinanzasRepository:
    def __init__(self, db: Session):
        self.db = db

    # ---- Caja ----
    def obtener_caja(self, caja_id: int) -> Caja | None:
        return self.db.get(Caja, caja_id)

    def obtener_caja_abierta(self) -> Caja | None:
        stmt = select(Caja).where(Caja.estado == "ABIERTA").order_by(Caja.id.desc())
        return self.db.scalar(stmt)

    def guardar_caja(self, caja: Caja) -> Caja:
        self.db.add(caja)
        self.db.commit()
        self.db.refresh(caja)
        return caja

    # ---- Movimientos de caja ----
    def listar_movimientos_caja(self, caja_id: int) -> list[MovimientoCaja]:
        stmt = (
            select(MovimientoCaja)
            .where(MovimientoCaja.caja_id == caja_id)
            .order_by(MovimientoCaja.fecha.asc(), MovimientoCaja.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def agregar_movimiento(self, movimiento: MovimientoCaja) -> MovimientoCaja:
        self.db.add(movimiento)
        self.db.flush()
        return movimiento

    # ---- Comprobantes ----
    def siguiente_numero_comprobante(self) -> str:
        ultimo_id = self.db.scalar(select(func.coalesce(func.max(Comprobante.id), 0))) or 0
        return f"001-001-{ultimo_id + 1:09d}"

    def agregar_comprobante(self, comprobante: Comprobante) -> Comprobante:
        self.db.add(comprobante)
        self.db.flush()
        return comprobante

    def obtener_comprobante(self, comprobante_id: int) -> Comprobante | None:
        stmt = (
            select(Comprobante)
            .options(
                joinedload(Comprobante.detalles),
                joinedload(Comprobante.asiento).joinedload(AsientoContable.partidas),
            )
            .where(Comprobante.id == comprobante_id)
        )
        return self.db.scalars(stmt).unique().first()

    def listar_comprobantes(
        self,
        desde: date | None = None,
        hasta: date | None = None,
    ) -> list[Comprobante]:
        stmt = select(Comprobante).order_by(Comprobante.fecha_emision.desc(), Comprobante.id.desc())
        if desde is not None:
            inicio = datetime.combine(desde, time.min, tzinfo=ZONA_ECUADOR)
            stmt = stmt.where(Comprobante.fecha_emision >= inicio)
        if hasta is not None:
            fin = datetime.combine(hasta, time.max, tzinfo=ZONA_ECUADOR)
            stmt = stmt.where(Comprobante.fecha_emision <= fin)
        return list(self.db.scalars(stmt).all())

    # ---- Contabilidad ----
    def siguiente_numero_asiento(self) -> str:
        ultimo_id = self.db.scalar(select(func.coalesce(func.max(AsientoContable.id), 0))) or 0
        return f"AS-{ultimo_id + 1:06d}"

    def agregar_asiento(self, asiento: AsientoContable) -> AsientoContable:
        self.db.add(asiento)
        self.db.flush()
        return asiento

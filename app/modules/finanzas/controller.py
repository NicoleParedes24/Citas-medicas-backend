from datetime import date

from fastapi import APIRouter, Body, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.response import ResponseRest, success_response
from app.modules.finanzas.schemas import (
    CajaAbrirRequest,
    CajaCerrarRequest,
    ComprobanteCreate,
    EgresoCreate,
)
from app.modules.finanzas.service import FinanzasService

router = APIRouter(prefix="", tags=["Finanzas"])


@router.post(
    "/cajas/abrir",
    response_model=ResponseRest,
    status_code=status.HTTP_201_CREATED,
    summary="Abrir turno de caja",
)
def abrir_caja(
    datos: CajaAbrirRequest,
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success_response(FinanzasService(db).abrir_caja(datos, int(user["sub"])))


@router.post(
    "/cajas/{caja_id}/cerrar",
    response_model=ResponseRest,
    summary="Cerrar turno de caja",
)
def cerrar_caja(
    caja_id: int,
    datos: CajaCerrarRequest | None = Body(default=None),
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success_response(FinanzasService(db).cerrar_caja(caja_id, datos, int(user["sub"])))


@router.get(
    "/cajas/{caja_id}",
    response_model=ResponseRest,
    summary="Consultar saldo y estado de caja",
)
def ver_caja(
    caja_id: int,
    _: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success_response(FinanzasService(db).ver_caja(caja_id))


@router.get(
    "/cajas/{caja_id}/movimientos",
    response_model=ResponseRest,
    summary="Listar diario de movimientos de caja",
)
def listar_movimientos_caja(
    caja_id: int,
    _: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success_response(FinanzasService(db).listar_movimientos(caja_id))


@router.post(
    "/comprobantes",
    response_model=ResponseRest,
    status_code=status.HTTP_201_CREATED,
    summary="Emitir comprobante de cobro (atómico con caja y contabilidad)",
)
def emitir_comprobante(
    datos: ComprobanteCreate,
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success_response(FinanzasService(db).emitir_comprobante(datos, int(user["sub"])))


@router.get(
    "/comprobantes",
    response_model=ResponseRest,
    summary="Listar comprobantes por rango de fechas",
)
def listar_comprobantes(
    desde: date | None = Query(default=None),
    hasta: date | None = Query(default=None),
    _: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success_response(FinanzasService(db).listar_comprobantes(desde, hasta))


@router.get(
    "/comprobantes/{comprobante_id}",
    response_model=ResponseRest,
    summary="Consultar comprobante con detalles y asiento contable",
)
def ver_comprobante(
    comprobante_id: int,
    _: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success_response(FinanzasService(db).ver_comprobante(comprobante_id))


@router.post(
    "/egresos",
    response_model=ResponseRest,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar egreso de caja y asiento contable",
)
def registrar_egreso(
    datos: EgresoCreate,
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success_response(FinanzasService(db).registrar_egreso(datos, int(user["sub"])))

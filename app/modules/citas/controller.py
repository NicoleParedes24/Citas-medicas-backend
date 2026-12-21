from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.response import ResponseRest, success_response
from app.modules.citas.schemas import (
    CitaCancelar,
    CitaCreate,
    CitaReprogramar,
    CitaResponse,
)
from app.modules.citas.service import CitaService

router = APIRouter(prefix="/citas", tags=["Citas"])
public_router = APIRouter(prefix="/public/citas", tags=["Público"])


@router.post(
    "",
    response_model=ResponseRest,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar nueva cita",
)
def crear_cita(data: CitaCreate, db: Session = Depends(get_db)) -> ResponseRest:
    cita = CitaService(db).crear_cita(data)
    return success_response(CitaResponse.model_validate(cita).model_dump())


@router.get("", response_model=ResponseRest, summary="Listar citas")
def listar_citas(db: Session = Depends(get_db)) -> ResponseRest:
    citas = CitaService(db).listar_citas()
    return success_response(
        [CitaResponse.model_validate(c).model_dump() for c in citas]
    )


@router.get("/{cita_id}", response_model=ResponseRest, summary="Consultar cita")
def obtener_cita(cita_id: int, db: Session = Depends(get_db)) -> ResponseRest:
    cita = CitaService(db).obtener_cita(cita_id)
    return success_response(CitaResponse.model_validate(cita).model_dump())


@router.put(
    "/{cita_id}/reprogramar",
    response_model=ResponseRest,
    summary="Reprogramar cita",
)
def reprogramar_cita(
    cita_id: int, data: CitaReprogramar, db: Session = Depends(get_db)
) -> ResponseRest:
    cita = CitaService(db).reprogramar_cita(cita_id, data)
    return success_response(CitaResponse.model_validate(cita).model_dump())


@router.patch(
    "/{cita_id}/cancelar",
    response_model=ResponseRest,
    summary="Cancelar cita",
)
def cancelar_cita(
    cita_id: int, data: CitaCancelar, db: Session = Depends(get_db)
) -> ResponseRest:
    cita = CitaService(db).cancelar_cita(cita_id, data)
    return success_response(CitaResponse.model_validate(cita).model_dump())


@router.patch(
    "/{cita_id}/atender",
    response_model=ResponseRest,
    summary="Marcar cita como atendida",
)
def atender_cita(cita_id: int, db: Session = Depends(get_db)) -> ResponseRest:
    cita = CitaService(db).atender_cita(cita_id)
    return success_response(CitaResponse.model_validate(cita).model_dump())


@public_router.get(
    "/{cedula}",
    response_model=ResponseRest,
    summary="Consultar citas por cédula (público)",
)
def consultar_citas_publicas(cedula: str, db: Session = Depends(get_db)) -> ResponseRest:
    citas = CitaService(db).listar_publicas_por_cedula(cedula)
    return success_response(
        [CitaResponse.model_validate(c).model_dump() for c in citas]
    )
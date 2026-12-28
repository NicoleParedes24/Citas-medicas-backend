from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.core.response import ResponseRest, success_response
from app.modules.consultas.schemas import (
    ConsultaCreate,
    ConsultaFinalizar,
    ConsultaResponse,
    ConsultaUpdate,
    HistoriaClinicaResponse,
    OrdenExamenCreate,
    OrdenExamenResponse,
    PrescripcionCreate,
    PrescripcionResponse,
)
from app.modules.consultas.service import ConsultasService

router = APIRouter(tags=["Consultas"])


@router.post(
    "/consultas",
    response_model=ResponseRest,
    status_code=status.HTTP_201_CREATED,
    summary="Iniciar una consulta médica",
)
def crear_consulta(
    datos: ConsultaCreate,
    _: dict = Depends(require_permission("consultas", "crear")),
    db: Session = Depends(get_db),
) -> ResponseRest:
    consulta = ConsultasService(db).crear(datos)
    return success_response(ConsultaResponse.model_validate(consulta).model_dump())


@router.get(
    "/consultas",
    response_model=ResponseRest,
    summary="Listar consultas",
)
def listar_consultas(
    _: dict = Depends(require_permission("consultas", "listar")),
    db: Session = Depends(get_db),
) -> ResponseRest:
    consultas = ConsultasService(db).listar()
    return success_response(
        [ConsultaResponse.model_validate(c).model_dump() for c in consultas]
    )


@router.get(
    "/consultas/{consulta_id}",
    response_model=ResponseRest,
    summary="Ver consulta por ID",
)
def ver_consulta(
    consulta_id: int,
    _: dict = Depends(require_permission("consultas", "ver")),
    db: Session = Depends(get_db),
) -> ResponseRest:
    consulta = ConsultasService(db).ver(consulta_id)
    return success_response(ConsultaResponse.model_validate(consulta).model_dump())


@router.patch(
    "/consultas/{consulta_id}",
    response_model=ResponseRest,
    summary="Actualizar datos de una consulta en curso",
)
def actualizar_consulta(
    consulta_id: int,
    datos: ConsultaUpdate,
    _: dict = Depends(require_permission("consultas", "actualizar")),
    db: Session = Depends(get_db),
) -> ResponseRest:
    consulta = ConsultasService(db).actualizar(consulta_id, datos)
    return success_response(ConsultaResponse.model_validate(consulta).model_dump())


@router.patch(
    "/consultas/{consulta_id}/finalizar",
    response_model=ResponseRest,
    summary="Finalizar una consulta médica",
)
def finalizar_consulta(
    consulta_id: int,
    datos: ConsultaFinalizar,
    _: dict = Depends(require_permission("consultas", "finalizar")),
    db: Session = Depends(get_db),
) -> ResponseRest:
    consulta = ConsultasService(db).finalizar(consulta_id, datos)
    return success_response(ConsultaResponse.model_validate(consulta).model_dump())


@router.get(
    "/pacientes/{paciente_id}/historia-clinica",
    response_model=ResponseRest,
    summary="Obtener historia clínica del paciente",
)
def historia_clinica(
    paciente_id: int,
    _: dict = Depends(require_permission("consultas", "ver")),
    db: Session = Depends(get_db),
) -> ResponseRest:
    historia = ConsultasService(db).historia_clinica(paciente_id)
    return success_response(HistoriaClinicaResponse(**historia).model_dump())


# ---- Prescripciones ----

@router.post(
    "/consultas/{consulta_id}/prescripciones",
    response_model=ResponseRest,
    status_code=status.HTTP_201_CREATED,
    summary="Agregar prescripción a una consulta",
)
def agregar_prescripcion(
    consulta_id: int,
    datos: PrescripcionCreate,
    _: dict = Depends(require_permission("consultas", "actualizar")),
    db: Session = Depends(get_db),
) -> ResponseRest:
    prescripcion = ConsultasService(db).agregar_prescripcion(consulta_id, datos)
    return success_response(PrescripcionResponse.model_validate(prescripcion).model_dump())


# ---- Órdenes de examen ----

@router.post(
    "/consultas/{consulta_id}/ordenes-examen",
    response_model=ResponseRest,
    status_code=status.HTTP_201_CREATED,
    summary="Agregar orden de examen a una consulta",
)
def agregar_orden_examen(
    consulta_id: int,
    datos: OrdenExamenCreate,
    _: dict = Depends(require_permission("consultas", "actualizar")),
    db: Session = Depends(get_db),
) -> ResponseRest:
    orden = ConsultasService(db).agregar_orden_examen(consulta_id, datos)
    return success_response(OrdenExamenResponse.model_validate(orden).model_dump())

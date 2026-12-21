from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.response import ResponseRest, success_response
from app.modules.colaboradores.schemas import (
    ColaboradorCreate,
    ColaboradorUpdate,
    EspecialidadCreate,
    HorarioCreate,
)
from app.modules.colaboradores.service import ColaboradoresService

router = APIRouter(prefix="", tags=["Colaboradores"])


@router.get("/especialidades", response_model=ResponseRest, summary="Listar especialidades")
def listar_especialidades(
    _: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success_response(ColaboradoresService(db).listar_especialidades())


@router.post(
    "/especialidades",
    response_model=ResponseRest,
    status_code=status.HTTP_201_CREATED,
    summary="Crear especialidad",
)
def crear_especialidad(
    datos: EspecialidadCreate,
    _: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success_response(ColaboradoresService(db).crear_especialidad(datos))


@router.post(
    "/colaboradores",
    response_model=ResponseRest,
    status_code=status.HTTP_201_CREATED,
    summary="Crear médico o colaborador",
)
def crear_colaborador(
    datos: ColaboradorCreate,
    _: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success_response(ColaboradoresService(db).crear_colaborador(datos))


@router.get("/colaboradores", response_model=ResponseRest, summary="Listar colaboradores")
def listar_colaboradores(
    tipo: str | None = Query(default=None),
    especialidad_id: int | None = Query(default=None),
    _: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success_response(ColaboradoresService(db).listar_colaboradores(tipo, especialidad_id))


@router.get("/colaboradores/{colaborador_id}", response_model=ResponseRest, summary="Ver un colaborador")
def ver_colaborador(
    colaborador_id: int,
    _: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success_response(ColaboradoresService(db).ver(colaborador_id))


@router.put("/colaboradores/{colaborador_id}", response_model=ResponseRest, summary="Modificar colaborador")
def actualizar_colaborador(
    colaborador_id: int,
    datos: ColaboradorUpdate,
    _: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success_response(ColaboradoresService(db).actualizar_colaborador(colaborador_id, datos))


@router.post(
    "/colaboradores/{colaborador_id}/horarios",
    response_model=ResponseRest,
    status_code=status.HTTP_201_CREATED,
    summary="Agregar horario de atención",
)
def agregar_horario(
    colaborador_id: int,
    datos: HorarioCreate,
    _: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success_response(ColaboradoresService(db).agregar_horario(colaborador_id, datos))


@router.get(
    "/colaboradores/{colaborador_id}/horarios",
    response_model=ResponseRest,
    summary="Listar horarios de un colaborador",
)
def listar_horarios(
    colaborador_id: int,
    _: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success_response(ColaboradoresService(db).listar_horarios(colaborador_id))


@router.delete("/horarios/{horario_id}", response_model=ResponseRest, summary="Eliminar un horario")
def eliminar_horario(
    horario_id: int,
    _: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success_response(ColaboradoresService(db).eliminar_horario(horario_id))

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.response import ResponseRest, success_response
from app.modules.reportes.service import ReportesService

router = APIRouter(prefix="/reportes", tags=["Reportes"])


def _respuesta_archivo(contenido: bytes, media_type: str, filename: str) -> Response:
    return Response(
        content=contenido,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get(
    "/historia-clinica/{paciente_id}",
    summary="Generar historia clínica del paciente en PDF",
    responses={200: {"content": {"application/pdf": {}}}},
)
def historia_clinica(
    paciente_id: int,
    _: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    contenido, media_type, filename = ReportesService(db).historia_clinica(paciente_id)
    return _respuesta_archivo(contenido, media_type, filename)


@router.get(
    "/libro-diario",
    summary="Generar libro diario por rango de fechas (PDF o Excel)",
    responses={200: {"content": {"application/pdf": {}, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": {}}}},
)
def libro_diario(
    desde: date = Query(...),
    hasta: date = Query(...),
    formato: Literal["pdf", "excel", "xlsx"] = Query(default="pdf"),
    _: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    contenido, media_type, filename = ReportesService(db).libro_diario(desde, hasta, formato)
    return _respuesta_archivo(contenido, media_type, filename)


@router.get(
    "/comprobantes",
    response_model=ResponseRest,
    summary="Resumen de comprobantes por rango de fechas",
    responses={200: {"content": {"application/pdf": {}, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": {}}}},
)
def comprobantes(
    desde: date = Query(...),
    hasta: date = Query(...),
    formato: Literal["json", "pdf", "excel", "xlsx"] = Query(default="json"),
    _: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    servicio = ReportesService(db)
    if formato == "json":
        return success_response(servicio.resumen_comprobantes(desde, hasta))
    contenido, media_type, filename = servicio.exportar_comprobantes(desde, hasta, formato)
    return _respuesta_archivo(contenido, media_type, filename)

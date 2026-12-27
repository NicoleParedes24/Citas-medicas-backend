from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.core.response import ResponseRest, success_response
from app.modules.certificados.schemas import CertificadoCreate, CertificadoResponse
from app.modules.certificados.service import CertificadosService

router = APIRouter(tags=["Certificados"])


@router.post(
    "/consultas/{consulta_id}/certificados",
    response_model=ResponseRest,
    status_code=status.HTTP_201_CREATED,
    summary="Generar certificado médico para una consulta finalizada",
)
def crear_certificado(
    consulta_id: int,
    datos: CertificadoCreate,
    _: dict = Depends(require_permission("certificados", "crear")),
    db: Session = Depends(get_db),
) -> ResponseRest:
    certificado = CertificadosService(db).crear(consulta_id, datos)
    return success_response(CertificadoResponse.model_validate(certificado).model_dump())


@router.get(
    "/certificados/{certificado_id}",
    response_model=ResponseRest,
    summary="Obtener un certificado médico por ID",
)
def ver_certificado(
    certificado_id: int,
    _: dict = Depends(require_permission("certificados", "ver")),
    db: Session = Depends(get_db),
) -> ResponseRest:
    certificado = CertificadosService(db).ver(certificado_id)
    return success_response(CertificadoResponse.model_validate(certificado).model_dump())

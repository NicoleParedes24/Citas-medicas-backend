from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.modules.pacientes.schemas import PacienteCreate, PacienteResponse, PacienteUpdate
from app.modules.pacientes.service import PacientesService

router = APIRouter(prefix="/pacientes", tags=["Pacientes"])


@router.post("", response_model=PacienteResponse, status_code=status.HTTP_201_CREATED, summary="Registrar paciente")
def crear_paciente(datos: PacienteCreate, _: dict = Depends(require_permission("pacientes", "crear")), db: Session = Depends(get_db)):
    return PacientesService(db).crear(datos)


@router.get("", response_model=list[PacienteResponse], summary="Listar y buscar pacientes")
def listar_pacientes(
    cedula: str | None = Query(default=None), apellidos: str | None = Query(default=None),
    _: dict = Depends(require_permission("pacientes", "listar")), db: Session = Depends(get_db),
):
    return PacientesService(db).listar(cedula, apellidos)


@router.get("/{paciente_id}", response_model=PacienteResponse, summary="Consultar paciente")
def ver_paciente(paciente_id: int, _: dict = Depends(require_permission("pacientes", "ver")), db: Session = Depends(get_db)):
    return PacientesService(db).ver(paciente_id)


@router.put("/{paciente_id}", response_model=PacienteResponse, summary="Modificar paciente")
def actualizar_paciente(paciente_id: int, datos: PacienteUpdate, _: dict = Depends(require_permission("pacientes", "actualizar")), db: Session = Depends(get_db)):
    return PacientesService(db).actualizar(paciente_id, datos)

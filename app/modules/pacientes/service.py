from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictoError, NoEncontradoError
from app.modules.pacientes.models import DatosFacturacionTercero, Paciente
from app.modules.pacientes.repository import PacientesRepository
from app.modules.pacientes.schemas import PacienteCreate, PacienteUpdate


class PacientesService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = PacientesRepository(db)

    def crear(self, datos: PacienteCreate) -> Paciente:
        if self.repo.por_cedula(datos.cedula):
            raise ConflictoError("La cédula ya está registrada", "cedula")
        paciente = Paciente(**datos.model_dump(exclude={"datos_facturacion_tercero"}))
        if datos.datos_facturacion_tercero:
            paciente.datos_facturacion_tercero = DatosFacturacionTercero(**datos.datos_facturacion_tercero.model_dump())
        try:
            return self.repo.guardar(paciente)
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictoError("La cédula ya está registrada", "cedula") from exc

    def listar(self, cedula: str | None = None, apellidos: str | None = None) -> list[Paciente]:
        return self.repo.listar(cedula, apellidos)

    def ver(self, paciente_id: int) -> Paciente:
        paciente = self.repo.get(paciente_id)
        if not paciente:
            raise NoEncontradoError("Paciente no encontrado")
        return paciente

    def actualizar(self, paciente_id: int, datos: PacienteUpdate) -> Paciente:
        paciente = self.ver(paciente_id)
        cambios = datos.model_dump(exclude_unset=True, exclude={"datos_facturacion_tercero"})
        for campo, valor in cambios.items():
            setattr(paciente, campo, valor)
        if "datos_facturacion_tercero" in datos.model_fields_set:
            tercero = datos.datos_facturacion_tercero
            if tercero is None:
                paciente.datos_facturacion_tercero = None
            elif paciente.datos_facturacion_tercero:
                for campo, valor in tercero.model_dump().items():
                    setattr(paciente.datos_facturacion_tercero, campo, valor)
            else:
                paciente.datos_facturacion_tercero = DatosFacturacionTercero(**tercero.model_dump())
        return self.repo.guardar(paciente)

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictoError, NoEncontradoError, ReglaNegocioError
from app.modules.citas.models import Cita, EstadoCita
from app.modules.consultas.models import Consulta, EstadoConsulta, OrdenExamen, Prescripcion
from app.modules.consultas.repository import ConsultasRepository
from app.modules.consultas.schemas import (
    ConsultaCreate,
    ConsultaFinalizar,
    ConsultaUpdate,
    OrdenExamenCreate,
    PrescripcionCreate,
)
from app.modules.pacientes.models import Paciente


class ConsultasService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ConsultasRepository(db)

    # ---- utilidades internas ----

    def _get_cita_valida(self, cita_id: int) -> Cita:
        cita = self.db.get(Cita, cita_id)
        if not cita:
            raise NoEncontradoError("Cita no encontrada")
        if cita.estado == EstadoCita.CANCELADA:
            raise ReglaNegocioError("No se puede iniciar una consulta sobre una cita cancelada")
        return cita

    def _get_consulta(self, consulta_id: int) -> Consulta:
        consulta = self.repo.get(consulta_id)
        if not consulta:
            raise NoEncontradoError("Consulta no encontrada")
        return consulta

    def _validar_no_finalizada(self, consulta: Consulta) -> None:
        if consulta.estado == EstadoConsulta.FINALIZADA:
            raise ConflictoError("La consulta ya está finalizada y no puede modificarse")

    def _get_paciente(self, paciente_id: int) -> Paciente:
        paciente = self.db.get(Paciente, paciente_id)
        if not paciente:
            raise NoEncontradoError("Paciente no encontrado")
        return paciente

    # ---- consultas ----

    def crear(self, datos: ConsultaCreate) -> Consulta:
        cita = self._get_cita_valida(datos.cita_id)

        # Una cita solo puede tener una consulta
        if self.repo.get_por_cita(datos.cita_id):
            raise ConflictoError("Ya existe una consulta para esta cita")

        consulta = Consulta(
            cita_id=cita.id,
            paciente_id=cita.paciente_id,
            colaborador_id=cita.colaborador_id,
            estado=EstadoConsulta.EN_CURSO,
            motivo=datos.motivo or cita.motivo,
            fecha_inicio=datetime.now(timezone.utc),
        )
        return self.repo.guardar(consulta)

    def listar(self) -> list[Consulta]:
        return self.repo.listar()

    def ver(self, consulta_id: int) -> Consulta:
        return self._get_consulta(consulta_id)

    def actualizar(self, consulta_id: int, datos: ConsultaUpdate) -> Consulta:
        consulta = self._get_consulta(consulta_id)
        self._validar_no_finalizada(consulta)
        for campo, valor in datos.model_dump(exclude_unset=True).items():
            setattr(consulta, campo, valor)
        return self.repo.guardar(consulta)

    def finalizar(self, consulta_id: int, datos: ConsultaFinalizar) -> Consulta:
        consulta = self._get_consulta(consulta_id)
        self._validar_no_finalizada(consulta)
        for campo, valor in datos.model_dump(exclude_unset=True).items():
            setattr(consulta, campo, valor)
        consulta.estado = EstadoConsulta.FINALIZADA
        consulta.fecha_fin = datetime.now(timezone.utc)
        return self.repo.guardar(consulta)

    # ---- historia clínica ----

    def historia_clinica(self, paciente_id: int) -> dict:
        self._get_paciente(paciente_id)
        consultas = self.repo.listar_por_paciente(paciente_id)
        return {"paciente_id": paciente_id, "consultas": consultas}

    # ---- prescripciones ----

    def agregar_prescripcion(self, consulta_id: int, datos: PrescripcionCreate) -> Prescripcion:
        consulta = self._get_consulta(consulta_id)
        self._validar_no_finalizada(consulta)
        prescripcion = Prescripcion(consulta_id=consulta_id, **datos.model_dump())
        return self.repo.guardar_prescripcion(prescripcion)

    # ---- órdenes de examen ----

    def agregar_orden_examen(self, consulta_id: int, datos: OrdenExamenCreate) -> OrdenExamen:
        consulta = self._get_consulta(consulta_id)
        self._validar_no_finalizada(consulta)
        orden = OrdenExamen(consulta_id=consulta_id, **datos.model_dump())
        return self.repo.guardar_orden_examen(orden)

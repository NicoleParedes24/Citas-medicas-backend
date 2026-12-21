from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.citas.models import Cita, EstadoCita
from app.modules.citas.repository import CitaRepository
from app.modules.citas.schemas import CitaCancelar, CitaCreate, CitaReprogramar
from app.modules.pacientes.models import Paciente


class CitaService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = CitaRepository(db)

    def _validar_horario(self, hora_inicio, hora_fin) -> None:
        if hora_fin <= hora_inicio:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="hora_fin debe ser mayor que hora_inicio",
            )

    def crear_cita(self, data: CitaCreate) -> Cita:
        self._validar_horario(data.hora_inicio, data.hora_fin)

        paciente = self.db.get(Paciente, data.paciente_id)
        if not paciente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Paciente no encontrado",
            )

        if self.repo.existe_cruce(
            data.colaborador_id, data.fecha, data.hora_inicio, data.hora_fin
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El colaborador ya tiene una cita en ese horario",
            )

        cita = Cita(**data.model_dump())
        return self.repo.crear(cita)

    def listar_citas(self) -> list[Cita]:
        return self.repo.listar()

    def obtener_cita(self, cita_id: int) -> Cita:
        cita = self.repo.obtener_por_id(cita_id)
        if not cita:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cita no encontrada",
            )
        return cita

    def reprogramar_cita(self, cita_id: int, data: CitaReprogramar) -> Cita:
        self._validar_horario(data.hora_inicio, data.hora_fin)
        cita = self.obtener_cita(cita_id)

        if cita.estado in (EstadoCita.ATENDIDA, EstadoCita.CANCELADA):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="No se puede reprogramar una cita atendida o cancelada",
            )

        if self.repo.existe_cruce(
            cita.colaborador_id,
            data.fecha,
            data.hora_inicio,
            data.hora_fin,
            excluir_cita_id=cita.id,
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El colaborador ya tiene una cita en ese horario",
            )

        cita.fecha = data.fecha
        cita.hora_inicio = data.hora_inicio
        cita.hora_fin = data.hora_fin
        cita.estado = EstadoCita.REPROGRAMADA
        return self.repo.actualizar(cita)

    def cancelar_cita(self, cita_id: int, data: CitaCancelar) -> Cita:
        cita = self.obtener_cita(cita_id)
        if cita.estado == EstadoCita.ATENDIDA:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="No se puede cancelar una cita ya atendida",
            )
        cita.estado = EstadoCita.CANCELADA
        cita.motivo_cancelacion = data.motivo_cancelacion
        return self.repo.actualizar(cita)

    def atender_cita(self, cita_id: int) -> Cita:
        cita = self.obtener_cita(cita_id)
        if cita.estado == EstadoCita.CANCELADA:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="No se puede atender una cita cancelada",
            )
        cita.estado = EstadoCita.ATENDIDA
        return self.repo.actualizar(cita)

    def listar_publicas_por_cedula(self, cedula: str) -> list[Cita]:
        return self.repo.listar_publicas_por_cedula(cedula)
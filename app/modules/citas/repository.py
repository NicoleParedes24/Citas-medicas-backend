from datetime import date, time

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.citas.models import Cita, EstadoCita
from app.modules.pacientes.models import Paciente


class CitaRepository:
    def __init__(self, db: Session):
        self.db = db

    def crear(self, cita: Cita) -> Cita:
        self.db.add(cita)
        self.db.commit()
        self.db.refresh(cita)
        return cita

    def obtener_por_id(self, cita_id: int) -> Cita | None:
        return self.db.get(Cita, cita_id)

    def listar(self) -> list[Cita]:
        stmt = select(Cita).order_by(Cita.fecha.desc(), Cita.hora_inicio.desc())
        return list(self.db.scalars(stmt).all())

    def actualizar(self, cita: Cita) -> Cita:
        self.db.commit()
        self.db.refresh(cita)
        return cita

    def existe_cruce(
        self,
        colaborador_id: int,
        fecha: date,
        hora_inicio: time,
        hora_fin: time,
        excluir_cita_id: int | None = None,
    ) -> bool:
        stmt = select(Cita).where(
            Cita.colaborador_id == colaborador_id,
            Cita.fecha == fecha,
            Cita.estado.in_([EstadoCita.PROGRAMADA, EstadoCita.REPROGRAMADA]),
            Cita.hora_inicio < hora_fin,
            Cita.hora_fin > hora_inicio,
        )
        if excluir_cita_id is not None:
            stmt = stmt.where(Cita.id != excluir_cita_id)
        return self.db.scalars(stmt).first() is not None

    def listar_publicas_por_cedula(self, cedula: str) -> list[Cita]:
        # TODO: Hacer join con Colaborador y Especialidad cuando el módulo colaboradores tenga modelos
        stmt = (
            select(Cita)
            .join(Paciente, Cita.paciente_id == Paciente.id)
            .where(Paciente.cedula == cedula)
            .order_by(Cita.fecha.desc(), Cita.hora_inicio.desc())
        )
        return list(self.db.scalars(stmt).all())
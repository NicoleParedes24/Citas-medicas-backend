from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.modules.consultas.models import Consulta, OrdenExamen, Prescripcion


class ConsultasRepository:
    def __init__(self, db: Session):
        self.db = db

    def _con_relaciones(self):
        return select(Consulta).options(
            selectinload(Consulta.prescripciones),
            selectinload(Consulta.ordenes_examen),
        )

    def get(self, consulta_id: int) -> Consulta | None:
        stmt = self._con_relaciones().where(Consulta.id == consulta_id)
        return self.db.scalar(stmt)

    def get_por_cita(self, cita_id: int) -> Consulta | None:
        stmt = self._con_relaciones().where(Consulta.cita_id == cita_id)
        return self.db.scalar(stmt)

    def listar(self) -> list[Consulta]:
        stmt = self._con_relaciones().order_by(Consulta.fecha_inicio.desc())
        return list(self.db.scalars(stmt))

    def listar_por_paciente(self, paciente_id: int) -> list[Consulta]:
        stmt = (
            self._con_relaciones()
            .where(Consulta.paciente_id == paciente_id)
            .order_by(Consulta.fecha_inicio.desc())
        )
        return list(self.db.scalars(stmt))

    def guardar(self, consulta: Consulta) -> Consulta:
        self.db.add(consulta)
        self.db.commit()
        return self.get(consulta.id)  # type: ignore[return-value]

    def guardar_prescripcion(self, prescripcion: Prescripcion) -> Prescripcion:
        self.db.add(prescripcion)
        self.db.commit()
        self.db.refresh(prescripcion)
        return prescripcion

    def get_prescripcion(self, prescripcion_id: int) -> Prescripcion | None:
        return self.db.get(Prescripcion, prescripcion_id)

    def guardar_orden_examen(self, orden: OrdenExamen) -> OrdenExamen:
        self.db.add(orden)
        self.db.commit()
        self.db.refresh(orden)
        return orden

    def get_orden_examen(self, orden_id: int) -> OrdenExamen | None:
        return self.db.get(OrdenExamen, orden_id)

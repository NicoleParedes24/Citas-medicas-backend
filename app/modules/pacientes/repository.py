from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.modules.pacientes.models import DatosFacturacionTercero, Paciente


class PacientesRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, paciente_id: int) -> Paciente | None:
        stmt = select(Paciente).where(Paciente.id == paciente_id).options(selectinload(Paciente.datos_facturacion_tercero))
        return self.db.scalar(stmt)

    def por_cedula(self, cedula: str) -> Paciente | None:
        return self.db.scalar(select(Paciente).where(Paciente.cedula == cedula))

    def listar(self, cedula: str | None = None, apellidos: str | None = None) -> list[Paciente]:
        stmt = select(Paciente).options(selectinload(Paciente.datos_facturacion_tercero))
        if cedula:
            stmt = stmt.where(Paciente.cedula == cedula)
        if apellidos:
            stmt = stmt.where(Paciente.apellidos.ilike(f"%{apellidos}%"))
        return list(self.db.scalars(stmt.order_by(Paciente.apellidos, Paciente.nombres)))

    def guardar(self, paciente: Paciente) -> Paciente:
        self.db.add(paciente)
        self.db.commit()
        return self.get(paciente.id)  # type: ignore[return-value]

    def guardar_facturacion(self, datos: DatosFacturacionTercero) -> DatosFacturacionTercero:
        self.db.add(datos)
        self.db.flush()
        return datos

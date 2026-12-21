from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.modules.colaboradores.models import Colaborador, Especialidad, Horario


class ColaboradoresRepository:
    def __init__(self, db: Session):
        self.db = db

    # ---- Especialidades ----
    def listar_especialidades(self) -> list[Especialidad]:
        return list(self.db.scalars(select(Especialidad).order_by(Especialidad.nombre)))

    def get_especialidad(self, especialidad_id: int) -> Especialidad | None:
        return self.db.get(Especialidad, especialidad_id)

    def get_especialidad_nombre(self, nombre: str) -> Especialidad | None:
        return self.db.scalar(select(Especialidad).where(Especialidad.nombre == nombre))

    def guardar_especialidad(self, especialidad: Especialidad) -> Especialidad:
        self.db.add(especialidad)
        self.db.commit()
        self.db.refresh(especialidad)
        return especialidad

    # ---- Colaboradores ----
    def _con_relaciones(self):
        return select(Colaborador).options(
            selectinload(Colaborador.especialidad),
            selectinload(Colaborador.horarios),
        )

    def get_colaborador(self, colaborador_id: int) -> Colaborador | None:
        stmt = self._con_relaciones().where(Colaborador.id == colaborador_id)
        return self.db.scalar(stmt)

    def get_colaborador_cedula(self, cedula: str) -> Colaborador | None:
        return self.db.scalar(select(Colaborador).where(Colaborador.cedula == cedula))

    def listar_colaboradores(
        self,
        tipo: str | None = None,
        especialidad_id: int | None = None,
    ) -> list[Colaborador]:
        stmt = self._con_relaciones().order_by(Colaborador.apellidos, Colaborador.nombres)
        if tipo:
            stmt = stmt.where(Colaborador.tipo == tipo.strip().upper())
        if especialidad_id is not None:
            stmt = stmt.where(Colaborador.especialidad_id == especialidad_id)
        return list(self.db.scalars(stmt))

    def guardar_colaborador(self, colaborador: Colaborador) -> Colaborador:
        self.db.add(colaborador)
        self.db.commit()
        return self.get_colaborador(colaborador.id)  # type: ignore[return-value]

    # ---- Horarios ----
    def get_horario(self, horario_id: int) -> Horario | None:
        return self.db.get(Horario, horario_id)

    def listar_horarios(self, colaborador_id: int) -> list[Horario]:
        stmt = (
            select(Horario)
            .where(Horario.colaborador_id == colaborador_id)
            .order_by(Horario.dia_semana, Horario.hora_inicio, Horario.id)
        )
        return list(self.db.scalars(stmt))

    def buscar_cruce_horario(
        self,
        colaborador_id: int,
        dia_semana: str,
        hora_inicio,
        hora_fin,
        excluir_id: int | None = None,
    ) -> Horario | None:
        stmt = select(Horario).where(
            Horario.colaborador_id == colaborador_id,
            Horario.dia_semana == dia_semana,
            Horario.hora_inicio < hora_fin,
            Horario.hora_fin > hora_inicio,
        )
        if excluir_id is not None:
            stmt = stmt.where(Horario.id != excluir_id)
        return self.db.scalar(stmt)

    def guardar_horario(self, horario: Horario) -> Horario:
        self.db.add(horario)
        self.db.commit()
        self.db.refresh(horario)
        return horario

    def eliminar_horario(self, horario: Horario) -> None:
        self.db.delete(horario)
        self.db.commit()

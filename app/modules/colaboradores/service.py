from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictoError, NoEncontradoError
from app.modules.colaboradores.models import Colaborador, Especialidad, Horario
from app.modules.colaboradores.repository import ColaboradoresRepository
from app.modules.colaboradores.schemas import (
    ColaboradorCreate,
    ColaboradorResponse,
    ColaboradorUpdate,
    EspecialidadCreate,
    EspecialidadResponse,
    HorarioCreate,
    HorarioResponse,
)


class ColaboradoresService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ColaboradoresRepository(db)

    # ---- Especialidades ----
    def listar_especialidades(self) -> list[dict]:
        return [
            EspecialidadResponse.model_validate(e).model_dump(mode="json")
            for e in self.repo.listar_especialidades()
        ]

    def crear_especialidad(self, datos: EspecialidadCreate) -> dict:
        if self.repo.get_especialidad_nombre(datos.nombre):
            raise ConflictoError("La especialidad ya existe", "nombre")
        especialidad = Especialidad(**datos.model_dump())
        try:
            guardada = self.repo.guardar_especialidad(especialidad)
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictoError("La especialidad ya existe", "nombre") from exc
        return EspecialidadResponse.model_validate(guardada).model_dump(mode="json")

    # ---- Colaboradores ----
    def crear_colaborador(self, datos: ColaboradorCreate) -> dict:
        if self.repo.get_colaborador_cedula(datos.cedula):
            raise ConflictoError("La cédula ya está registrada", "cedula")
        if datos.especialidad_id is not None and not self.repo.get_especialidad(datos.especialidad_id):
            raise NoEncontradoError("Especialidad no encontrada")
        cambios = datos.model_dump()
        cambios["email"] = str(cambios["email"]) if cambios["email"] is not None else None
        colaborador = Colaborador(**cambios)
        try:
            guardado = self.repo.guardar_colaborador(colaborador)
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictoError("La cédula ya está registrada", "cedula") from exc
        return ColaboradorResponse.model_validate(guardado).model_dump(mode="json")

    def listar_colaboradores(
        self,
        tipo: str | None = None,
        especialidad_id: int | None = None,
    ) -> list[dict]:
        colaboradores = self.repo.listar_colaboradores(tipo, especialidad_id)
        return [ColaboradorResponse.model_validate(c).model_dump(mode="json") for c in colaboradores]

    def ver_colaborador(self, colaborador_id: int) -> Colaborador:
        colaborador = self.repo.get_colaborador(colaborador_id)
        if not colaborador:
            raise NoEncontradoError("Colaborador no encontrado")
        return colaborador

    def ver(self, colaborador_id: int) -> dict:
        return ColaboradorResponse.model_validate(self.ver_colaborador(colaborador_id)).model_dump(mode="json")

    def actualizar_colaborador(self, colaborador_id: int, datos: ColaboradorUpdate) -> dict:
        colaborador = self.ver_colaborador(colaborador_id)
        cambios = datos.model_dump(exclude_unset=True)
        if "especialidad_id" in cambios and cambios["especialidad_id"] is not None:
            if not self.repo.get_especialidad(cambios["especialidad_id"]):
                raise NoEncontradoError("Especialidad no encontrada")
        if "email" in cambios and cambios["email"] is not None:
            cambios["email"] = str(cambios["email"])
        for campo, valor in cambios.items():
            setattr(colaborador, campo, valor)
        guardado = self.repo.guardar_colaborador(colaborador)
        return ColaboradorResponse.model_validate(guardado).model_dump(mode="json")

    # ---- Horarios ----
    def agregar_horario(self, colaborador_id: int, datos: HorarioCreate) -> dict:
        self.ver_colaborador(colaborador_id)
        cruce = self.repo.buscar_cruce_horario(
            colaborador_id, datos.dia_semana, datos.hora_inicio, datos.hora_fin
        )
        if cruce:
            raise ConflictoError(
                "El horario se cruza con otro horario del mismo colaborador",
                "hora_inicio",
            )
        horario = Horario(colaborador_id=colaborador_id, **datos.model_dump())
        try:
            guardado = self.repo.guardar_horario(horario)
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictoError(
                "El horario se cruza con otro horario del mismo colaborador",
                "hora_inicio",
            ) from exc
        return HorarioResponse.model_validate(guardado).model_dump(mode="json")

    def listar_horarios(self, colaborador_id: int) -> list[dict]:
        self.ver_colaborador(colaborador_id)
        return [
            HorarioResponse.model_validate(h).model_dump(mode="json")
            for h in self.repo.listar_horarios(colaborador_id)
        ]

    def eliminar_horario(self, horario_id: int) -> dict:
        horario = self.repo.get_horario(horario_id)
        if not horario:
            raise NoEncontradoError("Horario no encontrado")
        respuesta = HorarioResponse.model_validate(horario).model_dump(mode="json")
        self.repo.eliminar_horario(horario)
        return respuesta

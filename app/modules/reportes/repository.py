from datetime import date, datetime, time
from typing import Any

from sqlalchemy import MetaData, Table, inspect, or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.modules.colaboradores.models import Colaborador
from app.modules.finanzas.models import ZONA_ECUADOR, AsientoContable


class ReportesRepository:
    """Lecturas para reportes. No define ni modifica tablas propias."""

    def __init__(self, db: Session):
        self.db = db
        self._tablas_reflejadas: dict[str, Table | None] = {}

    # ---- Utilidades de reflexión para tablas de otros módulos ----
    def _tabla(self, nombre: str) -> Table | None:
        if nombre not in self._tablas_reflejadas:
            try:
                inspector = inspect(self.db.connection())
                if not inspector.has_table(nombre):
                    self._tablas_reflejadas[nombre] = None
                else:
                    metadata = MetaData()
                    self._tablas_reflejadas[nombre] = Table(nombre, metadata, autoload_with=self.db.connection())
            except SQLAlchemyError:
                self._tablas_reflejadas[nombre] = None
        return self._tablas_reflejadas[nombre]

    @staticmethod
    def _columna(tabla: Table, *candidatos: str) -> str | None:
        columnas = {columna.name.lower(): columna.name for columna in tabla.columns}
        for candidato in candidatos:
            if candidato.lower() in columnas:
                return columnas[candidato.lower()]
        return None

    @staticmethod
    def _valor(fila: dict[str, Any], *candidatos: str) -> Any:
        normalizada = {str(clave).lower(): valor for clave, valor in fila.items()}
        for candidato in candidatos:
            if candidato.lower() in normalizada and normalizada[candidato.lower()] is not None:
                return normalizada[candidato.lower()]
        return None

    @staticmethod
    def _fecha_texto(valor: Any) -> str | None:
        if valor is None:
            return None
        if isinstance(valor, datetime):
            return valor.strftime("%Y-%m-%d %H:%M")
        if isinstance(valor, date):
            return valor.strftime("%Y-%m-%d")
        return str(valor)

    def _nombre_colaborador(self, colaborador_id: Any) -> str | None:
        if colaborador_id is None:
            return None
        try:
            colaborador = self.db.get(Colaborador, int(colaborador_id))
        except (TypeError, ValueError, SQLAlchemyError):
            return None
        if not colaborador:
            return None
        return f"{colaborador.nombres} {colaborador.apellidos}".strip()

    def _filas(self, tabla: Table, condiciones: list[Any], orden: Any = None) -> list[dict[str, Any]]:
        stmt = select(tabla)
        if condiciones:
            stmt = stmt.where(or_(*condiciones))
        if orden is not None:
            stmt = stmt.order_by(orden)
        return [dict(fila._mapping) for fila in self.db.execute(stmt).all()]

    # ---- Historia clínica ----
    def obtener_evolucion(self, paciente_id: int) -> list[dict[str, Any]]:
        tabla_consulta = self._tabla("consulta")
        if tabla_consulta is None:
            return []

        condiciones: list[Any] = []

        col_paciente = self._columna(tabla_consulta, "paciente_id")
        if col_paciente:
            condiciones.append(tabla_consulta.c[col_paciente] == paciente_id)

        tabla_hc = self._tabla("historia_clinica")
        col_hc_consulta = self._columna(tabla_consulta, "historia_clinica_id")
        if tabla_hc is not None and col_hc_consulta:
            col_hc_paciente = self._columna(tabla_hc, "paciente_id")
            col_hc_id = self._columna(tabla_hc, "id")
            if col_hc_paciente and col_hc_id:
                hc_ids = list(
                    self.db.scalars(
                        select(tabla_hc.c[col_hc_id]).where(tabla_hc.c[col_hc_paciente] == paciente_id)
                    ).all()
                )
                if hc_ids:
                    condiciones.append(tabla_consulta.c[col_hc_consulta].in_(hc_ids))

        tabla_cita = self._tabla("cita")
        col_cita_consulta = self._columna(tabla_consulta, "cita_id")
        if tabla_cita is not None and col_cita_consulta:
            col_cita_paciente = self._columna(tabla_cita, "paciente_id")
            col_cita_id = self._columna(tabla_cita, "id")
            if col_cita_paciente and col_cita_id:
                cita_ids = list(
                    self.db.scalars(
                        select(tabla_cita.c[col_cita_id]).where(tabla_cita.c[col_cita_paciente] == paciente_id)
                    ).all()
                )
                if cita_ids:
                    condiciones.append(tabla_consulta.c[col_cita_consulta].in_(cita_ids))

        if not condiciones:
            return []

        col_fecha = self._columna(
            tabla_consulta, "fecha_consulta", "fecha_atencion", "fecha", "creada_en", "created_at"
        )
        col_id = self._columna(tabla_consulta, "id")
        orden = tabla_consulta.c[col_fecha] if col_fecha else (tabla_consulta.c[col_id] if col_id else None)
        filas = self._filas(tabla_consulta, condiciones, orden)

        tabla_prescripcion = self._tabla("prescripcion")
        tabla_orden = self._tabla("orden_examen")
        consulta_ids = [
            fila[self._columna(tabla_consulta, "id")]
            for fila in filas
            if self._columna(tabla_consulta, "id") and fila.get(self._columna(tabla_consulta, "id")) is not None
        ]

        prescripciones_por_consulta = self._hijas_por_consulta(tabla_prescripcion, consulta_ids)
        ordenes_por_consulta = self._hijas_por_consulta(tabla_orden, consulta_ids)

        evolucion: list[dict[str, Any]] = []
        for fila in filas:
            consulta_id = self._valor(fila, "id")
            colaborador_id = self._valor(fila, "colaborador_id", "medico_id")
            if colaborador_id is None:
                cita_id = self._valor(fila, "cita_id")
                if cita_id is not None and tabla_cita is not None:
                    col_cita_id = self._columna(tabla_cita, "id")
                    col_cita_colaborador = self._columna(tabla_cita, "colaborador_id", "medico_id")
                    if col_cita_id and col_cita_colaborador:
                        cita = self.db.execute(
                            select(tabla_cita).where(tabla_cita.c[col_cita_id] == cita_id)
                        ).first()
                        if cita is not None:
                            colaborador_id = dict(cita._mapping).get(col_cita_colaborador)

            prescripciones = []
            for item in prescripciones_por_consulta.get(consulta_id, []):
                prescripciones.append(
                    {
                        "medicamento": self._valor(item, "medicamento", "nombre_medicamento", "descripcion", "nombre"),
                        "dosis": self._valor(item, "dosis", "dosis_indicada"),
                        "frecuencia": self._valor(item, "frecuencia"),
                        "duracion": self._valor(item, "duracion"),
                        "indicaciones": self._valor(item, "indicaciones", "observaciones"),
                        "cantidad": self._valor(item, "cantidad"),
                    }
                )

            ordenes = []
            for item in ordenes_por_consulta.get(consulta_id, []):
                ordenes.append(
                    {
                        "tipo_examen": self._valor(item, "tipo_examen", "examen", "tipo", "nombre"),
                        "descripcion": self._valor(item, "descripcion", "observaciones", "indicaciones"),
                        "estado": self._valor(item, "estado"),
                    }
                )

            evolucion.append(
                {
                    "id": consulta_id,
                    "fecha": self._fecha_texto(
                        self._valor(fila, "fecha_consulta", "fecha_atencion", "fecha", "creada_en", "created_at")
                    ),
                    "medico": self._nombre_colaborador(colaborador_id),
                    "sintomas": self._valor(fila, "sintomas", "sintomas_descripcion", "motivo_consulta"),
                    "diagnostico": self._valor(fila, "diagnostico", "diagnostico_descripcion"),
                    "tratamiento": self._valor(fila, "tratamiento", "plan_tratamiento"),
                    "estado": self._valor(fila, "estado"),
                    "prescripciones": prescripciones,
                    "ordenes": ordenes,
                }
            )
        return evolucion

    def _hijas_por_consulta(self, tabla: Table | None, consulta_ids: list[Any]) -> dict[Any, list[dict[str, Any]]]:
        if tabla is None or not consulta_ids:
            return {}
        col_consulta = self._columna(tabla, "consulta_id")
        if not col_consulta:
            return {}
        stmt = select(tabla).where(tabla.c[col_consulta].in_(consulta_ids))
        col_id = self._columna(tabla, "id")
        if col_id:
            stmt = stmt.order_by(tabla.c[col_id])
        resultado: dict[Any, list[dict[str, Any]]] = {}
        for fila_modelo in self.db.execute(stmt).all():
            fila = dict(fila_modelo._mapping)
            resultado.setdefault(fila.get(col_consulta), []).append(fila)
        return resultado

    # ---- Libro diario ----
    def listar_asientos(self, desde: date, hasta: date) -> list[AsientoContable]:
        inicio = datetime.combine(desde, time.min, tzinfo=ZONA_ECUADOR)
        fin = datetime.combine(hasta, time.max, tzinfo=ZONA_ECUADOR)
        stmt = (
            select(AsientoContable)
            .options(joinedload(AsientoContable.partidas))
            .where(AsientoContable.fecha >= inicio, AsientoContable.fecha <= fin)
            .order_by(AsientoContable.fecha.asc(), AsientoContable.id.asc())
        )
        return list(self.db.scalars(stmt).unique().all())

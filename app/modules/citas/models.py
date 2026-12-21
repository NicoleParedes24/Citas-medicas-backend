from datetime import date, time
from enum import Enum

from sqlalchemy import Date, Enum as SqlEnum, ForeignKey, Integer, String, Text, Time
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class EstadoCita(str, Enum):
    PROGRAMADA = "PROGRAMADA"
    REPROGRAMADA = "REPROGRAMADA"
    ATENDIDA = "ATENDIDA"
    CANCELADA = "CANCELADA"


class Cita(Base):
    __tablename__ = "cita"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    paciente_id: Mapped[int] = mapped_column(
        ForeignKey("paciente.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    # TODO: Agregar ForeignKey("colaborador.id") cuando app/modules/colaboradores/models.py esté definido
    colaborador_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    fecha: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    hora_inicio: Mapped[time] = mapped_column(Time, nullable=False)
    hora_fin: Mapped[time] = mapped_column(Time, nullable=False)
    motivo: Mapped[str | None] = mapped_column(String(255))
    estado: Mapped[EstadoCita] = mapped_column(
        SqlEnum(EstadoCita, name="estado_cita"),
        nullable=False,
        default=EstadoCita.PROGRAMADA,
    )
    motivo_cancelacion: Mapped[str | None] = mapped_column(Text)
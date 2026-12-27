from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import DateTime, Enum as SqlEnum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class EstadoConsulta(str, Enum):
    EN_CURSO = "EN_CURSO"
    FINALIZADA = "FINALIZADA"


class Consulta(Base):
    __tablename__ = "consulta"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cita_id: Mapped[int] = mapped_column(
        ForeignKey("cita.id", ondelete="RESTRICT"), nullable=False, unique=True, index=True
    )
    paciente_id: Mapped[int] = mapped_column(
        ForeignKey("paciente.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    colaborador_id: Mapped[int] = mapped_column(
        ForeignKey("colaborador.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    estado: Mapped[EstadoConsulta] = mapped_column(
        SqlEnum(EstadoConsulta, name="estado_consulta"),
        nullable=False,
        default=EstadoConsulta.EN_CURSO,
    )
    motivo: Mapped[str | None] = mapped_column(String(255))
    anamnesis: Mapped[str | None] = mapped_column(Text)
    diagnostico: Mapped[str | None] = mapped_column(Text)
    tratamiento: Mapped[str | None] = mapped_column(Text)
    fecha_inicio: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    fecha_fin: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    prescripciones: Mapped[list["Prescripcion"]] = relationship(
        back_populates="consulta", cascade="all, delete-orphan"
    )
    ordenes_examen: Mapped[list["OrdenExamen"]] = relationship(
        back_populates="consulta", cascade="all, delete-orphan"
    )
    certificados: Mapped[list["Certificado"]] = relationship(  # type: ignore[name-defined]
        back_populates="consulta", cascade="all, delete-orphan"
    )


class Prescripcion(Base):
    __tablename__ = "prescripcion"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    consulta_id: Mapped[int] = mapped_column(
        ForeignKey("consulta.id", ondelete="CASCADE"), nullable=False, index=True
    )
    medicamento: Mapped[str] = mapped_column(String(255), nullable=False)
    dosis: Mapped[str | None] = mapped_column(String(100))
    duracion: Mapped[str | None] = mapped_column(String(100))
    instrucciones: Mapped[str | None] = mapped_column(Text)

    consulta: Mapped["Consulta"] = relationship(back_populates="prescripciones")


class OrdenExamen(Base):
    __tablename__ = "orden_examen"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    consulta_id: Mapped[int] = mapped_column(
        ForeignKey("consulta.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tipo_examen: Mapped[str] = mapped_column(String(255), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text)

    consulta: Mapped["Consulta"] = relationship(back_populates="ordenes_examen")

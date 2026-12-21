from datetime import time

from sqlalchemy import Boolean, ForeignKey, Integer, String, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Especialidad(Base):
    __tablename__ = "especialidad"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    descripcion: Mapped[str | None] = mapped_column(String(255), nullable=True)

    colaboradores: Mapped[list["Colaborador"]] = relationship(back_populates="especialidad")


class Colaborador(Base):
    __tablename__ = "colaborador"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cedula: Mapped[str] = mapped_column(String(10), unique=True, index=True, nullable=False)
    nombres: Mapped[str] = mapped_column(String(120), nullable=False)
    apellidos: Mapped[str] = mapped_column(String(120), nullable=False)
    tipo: Mapped[str] = mapped_column(String(30), default="MEDICO", index=True, nullable=False)
    especialidad_id: Mapped[int | None] = mapped_column(
        ForeignKey("especialidad.id", ondelete="SET NULL"), nullable=True, index=True
    )
    telefono: Mapped[str | None] = mapped_column(String(30), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    direccion: Mapped[str | None] = mapped_column(String(255), nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    especialidad: Mapped[Especialidad | None] = relationship(back_populates="colaboradores")
    horarios: Mapped[list["Horario"]] = relationship(
        back_populates="colaborador",
        cascade="all, delete-orphan",
        order_by="Horario.dia_semana, Horario.hora_inicio, Horario.id",
    )


class Horario(Base):
    __tablename__ = "horario"
    __table_args__ = (
        UniqueConstraint(
            "colaborador_id",
            "dia_semana",
            "hora_inicio",
            "hora_fin",
            name="uq_horario_colaborador_dia_hora",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    colaborador_id: Mapped[int] = mapped_column(
        ForeignKey("colaborador.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dia_semana: Mapped[str] = mapped_column(String(15), nullable=False)
    hora_inicio: Mapped[time] = mapped_column(Time, nullable=False)
    hora_fin: Mapped[time] = mapped_column(Time, nullable=False)

    colaborador: Mapped[Colaborador] = relationship(back_populates="horarios")

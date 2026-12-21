from datetime import date

from sqlalchemy import Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class DatosFacturacionTercero(Base):
    __tablename__ = "datos_facturacion_tercero"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ruc: Mapped[str] = mapped_column(String(20), nullable=False)
    razon_social: Mapped[str] = mapped_column(String(200), nullable=False)
    direccion: Mapped[str | None] = mapped_column(String(255))
    telefono: Mapped[str | None] = mapped_column(String(30))
    email: Mapped[str | None] = mapped_column(String(255))
    paciente: Mapped["Paciente | None"] = relationship(back_populates="datos_facturacion_tercero", uselist=False)


class Paciente(Base):
    __tablename__ = "paciente"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    datos_facturacion_tercero_id: Mapped[int | None] = mapped_column(
        ForeignKey("datos_facturacion_tercero.id", ondelete="SET NULL"), nullable=True
    )
    cedula: Mapped[str] = mapped_column(String(10), unique=True, index=True, nullable=False)
    nombres: Mapped[str] = mapped_column(String(120), nullable=False)
    apellidos: Mapped[str] = mapped_column(String(120), nullable=False)
    fecha_nacimiento: Mapped[date | None] = mapped_column(Date)
    sexo: Mapped[str | None] = mapped_column(String(30))
    telefono: Mapped[str | None] = mapped_column(String(30))
    email: Mapped[str | None] = mapped_column(String(255))
    direccion: Mapped[str | None] = mapped_column(String(255))
    datos_facturacion_tercero: Mapped[DatosFacturacionTercero | None] = relationship(back_populates="paciente")

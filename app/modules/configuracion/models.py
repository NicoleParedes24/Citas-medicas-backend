from sqlalchemy import Boolean, ForeignKey, Integer, String, Table, Column
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


perfil_permiso = Table(
    "perfil_permiso",
    Base.metadata,
    Column("perfil_id", ForeignKey("perfil.id", ondelete="CASCADE"), primary_key=True),
    Column("permiso_id", ForeignKey("permiso.id", ondelete="CASCADE"), primary_key=True),
)


class Perfil(Base):
    __tablename__ = "perfil"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    descripcion: Mapped[str | None] = mapped_column(String(255))
    usuarios: Mapped[list["Usuario"]] = relationship(back_populates="perfil")
    permisos: Mapped[list["Permiso"]] = relationship(secondary=perfil_permiso, back_populates="perfiles")


class Permiso(Base):
    __tablename__ = "permiso"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recurso: Mapped[str] = mapped_column(String(100), nullable=False)
    accion: Mapped[str] = mapped_column(String(50), nullable=False)
    perfiles: Mapped[list[Perfil]] = relationship(secondary=perfil_permiso, back_populates="permisos")


class Usuario(Base):
    __tablename__ = "usuario"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    perfil_id: Mapped[int | None] = mapped_column(ForeignKey("perfil.id"))
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    perfil: Mapped[Perfil | None] = relationship(back_populates="usuarios")


class PlanCuenta(Base):
    __tablename__ = "plan_cuenta"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(30), unique=True, index=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    tipo: Mapped[str] = mapped_column(String(50), nullable=False)
    es_imputable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

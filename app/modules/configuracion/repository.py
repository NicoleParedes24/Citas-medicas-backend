from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.modules.configuracion.models import Perfil, Permiso, PlanCuenta, Usuario


class ConfiguracionRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_usuario(self, usuario_id: int) -> Usuario | None:
        return self.db.get(Usuario, usuario_id)

    def get_usuario_username(self, username: str) -> Usuario | None:
        stmt = select(Usuario).where(Usuario.username == username).options(selectinload(Usuario.perfil).selectinload(Perfil.permisos))
        return self.db.scalar(stmt)

    def get_usuario_email(self, email: str) -> Usuario | None:
        return self.db.scalar(select(Usuario).where(Usuario.email == email))

    def list_usuarios(self) -> list[Usuario]:
        return list(self.db.scalars(select(Usuario).order_by(Usuario.id)))

    def save_usuario(self, usuario: Usuario) -> Usuario:
        self.db.add(usuario)
        self.db.commit()
        self.db.refresh(usuario)
        return usuario

    def list_perfiles(self) -> list[Perfil]:
        return list(self.db.scalars(select(Perfil).order_by(Perfil.id)))

    def get_perfil(self, perfil_id: int) -> Perfil | None:
        stmt = select(Perfil).where(Perfil.id == perfil_id).options(selectinload(Perfil.permisos))
        return self.db.scalar(stmt)

    def get_perfil_nombre(self, nombre: str) -> Perfil | None:
        return self.db.scalar(select(Perfil).where(Perfil.nombre == nombre))

    def save_perfil(self, perfil: Perfil) -> Perfil:
        self.db.add(perfil)
        self.db.commit()
        self.db.refresh(perfil)
        return perfil

    def list_permisos(self) -> list[Permiso]:
        return list(self.db.scalars(select(Permiso).order_by(Permiso.id)))

    def get_permisos(self, ids: list[int]) -> list[Permiso]:
        return list(self.db.scalars(select(Permiso).where(Permiso.id.in_(ids)))) if ids else []

    def save_permiso(self, permiso: Permiso) -> Permiso:
        self.db.add(permiso)
        self.db.commit()
        self.db.refresh(permiso)
        return permiso

    def permiso_exists(self, recurso: str, accion: str) -> bool:
        stmt = select(Permiso.id).where(Permiso.recurso == recurso, Permiso.accion == accion)
        return self.db.scalar(stmt) is not None

    def list_plan_cuentas(self) -> list[PlanCuenta]:
        return list(self.db.scalars(select(PlanCuenta).order_by(PlanCuenta.codigo)))

    def get_plan_cuenta(self, cuenta_id: int) -> PlanCuenta | None:
        return self.db.get(PlanCuenta, cuenta_id)

    def get_plan_codigo(self, codigo: str) -> PlanCuenta | None:
        return self.db.scalar(select(PlanCuenta).where(PlanCuenta.codigo == codigo))

    def save_plan_cuenta(self, cuenta: PlanCuenta) -> PlanCuenta:
        self.db.add(cuenta)
        self.db.commit()
        self.db.refresh(cuenta)
        return cuenta

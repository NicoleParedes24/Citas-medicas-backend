"""Carga inicial idempotente. Ejecutar manualmente y nunca usar una clave real en Git."""
from sqlalchemy import select

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine, init_models
from app.core.security import hash_password
from app.modules.configuracion.models import Perfil, Permiso, PlanCuenta, Usuario

PERMISOS_BASE = {
    "usuarios": ["listar", "crear", "ver", "actualizar", "estado", "asignar_perfil"],
    "perfiles": ["listar", "crear", "asignar_permisos"],
    "permisos": ["listar", "crear"],
    "plan-cuentas": ["listar", "crear", "actualizar"],
    "pacientes": ["listar", "crear", "ver", "actualizar"],
    # Kenneth — Consultas y Certificados
    "consultas": ["crear", "listar", "ver", "actualizar", "finalizar"],
    "certificados": ["crear", "ver"],
}


def seed() -> None:
    init_models()
    if not (settings.admin_username and settings.admin_email and settings.admin_password):
        raise RuntimeError("Define ADMIN_USERNAME, ADMIN_EMAIL y ADMIN_PASSWORD en .env antes de ejecutar el seed")
    with SessionLocal() as db:
        perfiles: dict[str, Perfil] = {}
        for nombre in ("ADMINISTRADOR", "RECEPCION", "MEDICO", "CONTADOR"):
            perfil = db.scalar(select(Perfil).where(Perfil.nombre == nombre))
            if perfil is None:
                perfil = Perfil(nombre=nombre, descripcion=f"Perfil {nombre.lower()}")
                db.add(perfil)
            perfiles[nombre] = perfil

        permisos: dict[str, Permiso] = {}
        for recurso, acciones in PERMISOS_BASE.items():
            for accion in acciones:
                permiso = db.scalar(select(Permiso).where(Permiso.recurso == recurso, Permiso.accion == accion))
                if permiso is None:
                    permiso = Permiso(recurso=recurso, accion=accion)
                    db.add(permiso)
                permisos[f"{recurso}:{accion}"] = permiso
        db.flush()
        perfiles["ADMINISTRADOR"].permisos = list(permisos.values())

        usuario = db.scalar(select(Usuario).where(Usuario.username == settings.admin_username))
        if usuario is None:
            usuario = Usuario(
                username=settings.admin_username,
                email=settings.admin_email,
                password_hash=hash_password(settings.admin_password.get_secret_value()),
                activo=True,
                perfil=perfiles["ADMINISTRADOR"],
            )
            db.add(usuario)

        cuentas = [
            ("1.1", "Caja", "ACTIVO"),
            ("4.1", "Ingresos por servicios", "INGRESO"),
            ("2.1", "IVA por pagar", "PASIVO"),
        ]
        for codigo, nombre, tipo in cuentas:
            if db.scalar(select(PlanCuenta).where(PlanCuenta.codigo == codigo)) is None:
                db.add(PlanCuenta(codigo=codigo, nombre=nombre, tipo=tipo, es_imputable=True))
        db.commit()


if __name__ == "__main__":
    try:
        seed()
    finally:
        engine.dispose()

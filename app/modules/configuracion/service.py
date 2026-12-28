from sqlalchemy.orm import Session

from app.core.exceptions import ConflictoError, NoAutorizadoError, NoEncontradoError
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.configuracion.models import Perfil, Permiso, PlanCuenta, Usuario
from app.modules.configuracion.repository import ConfiguracionRepository
from app.modules.configuracion.schemas import PerfilCreate, PermisoCreate, PlanCuentaCreate, PlanCuentaUpdate, UsuarioCreate, UsuarioUpdate


class ConfiguracionService:
    def __init__(self, db: Session):
        self.repo = ConfiguracionRepository(db)

    def login(self, username: str, password: str) -> str:
        usuario = self.repo.get_usuario_username(username)
        if not usuario or len(password.encode()) > 72 or not verify_password(password, usuario.password_hash):
            raise NoAutorizadoError("Usuario o contraseña incorrectos")
        if not usuario.activo:
            raise NoAutorizadoError("El usuario está inactivo")
        permisos = [f"{p.recurso}:{p.accion}" for p in usuario.perfil.permisos] if usuario.perfil else []
        return create_access_token(str(usuario.id), {"username": usuario.username, "permisos": permisos})

    def listar_usuarios(self) -> list[Usuario]:
        return self.repo.list_usuarios()

    def ver_usuario(self, usuario_id: int) -> Usuario:
        usuario = self.repo.get_usuario(usuario_id)
        if not usuario:
            raise NoEncontradoError("Usuario no encontrado")
        return usuario

    def crear_usuario(self, datos: UsuarioCreate) -> Usuario:
        if self.repo.get_usuario_username(datos.username):
            raise ConflictoError("El nombre de usuario ya está registrado", "username")
        if self.repo.get_usuario_email(str(datos.email)):
            raise ConflictoError("El correo ya está registrado", "email")
        if datos.perfil_id is not None and not self.repo.get_perfil(datos.perfil_id):
            raise NoEncontradoError("Perfil no encontrado")
        usuario = Usuario(username=datos.username, email=str(datos.email), password_hash=hash_password(datos.password), perfil_id=datos.perfil_id)
        return self.repo.save_usuario(usuario)

    def actualizar_usuario(self, usuario_id: int, datos: UsuarioUpdate) -> Usuario:
        usuario = self.ver_usuario(usuario_id)
        cambios = datos.model_dump(exclude_unset=True)
        if "username" in cambios and cambios["username"] != usuario.username and self.repo.get_usuario_username(cambios["username"]):
            raise ConflictoError("El nombre de usuario ya está registrado", "username")
        if "email" in cambios and str(cambios["email"]) != usuario.email:
            if self.repo.get_usuario_email(str(cambios["email"])):
                raise ConflictoError("El correo ya está registrado", "email")
            cambios["email"] = str(cambios["email"])
        password = cambios.pop("password", None)
        for campo, valor in cambios.items():
            setattr(usuario, campo, valor)
        if password:
            usuario.password_hash = hash_password(password)
        return self.repo.save_usuario(usuario)

    def cambiar_estado(self, usuario_id: int, activo: bool) -> Usuario:
        usuario = self.ver_usuario(usuario_id)
        usuario.activo = activo
        return self.repo.save_usuario(usuario)

    def asignar_perfil(self, usuario_id: int, perfil_id: int) -> Usuario:
        usuario = self.ver_usuario(usuario_id)
        if not self.repo.get_perfil(perfil_id):
            raise NoEncontradoError("Perfil no encontrado")
        usuario.perfil_id = perfil_id
        return self.repo.save_usuario(usuario)

    def listar_perfiles(self) -> list[Perfil]:
        return self.repo.list_perfiles()

    def crear_perfil(self, datos: PerfilCreate) -> Perfil:
        if self.repo.get_perfil_nombre(datos.nombre):
            raise ConflictoError("El perfil ya existe", "nombre")
        return self.repo.save_perfil(Perfil(**datos.model_dump()))

    def asignar_permisos(self, perfil_id: int, permiso_ids: list[int]) -> Perfil:
        perfil = self.repo.get_perfil(perfil_id)
        if not perfil:
            raise NoEncontradoError("Perfil no encontrado")
        ids = set(permiso_ids)
        permisos = self.repo.get_permisos(list(ids))
        if len(permisos) != len(ids):
            raise NoEncontradoError("Uno o más permisos no existen")
        perfil.permisos = permisos
        return self.repo.save_perfil(perfil)

    def listar_permisos(self) -> list[Permiso]:
        return self.repo.list_permisos()

    def crear_permiso(self, datos: PermisoCreate) -> Permiso:
        if self.repo.permiso_exists(datos.recurso, datos.accion):
            raise ConflictoError("El permiso ya existe")
        return self.repo.save_permiso(Permiso(**datos.model_dump()))

    def listar_plan_cuentas(self) -> list[PlanCuenta]:
        return self.repo.list_plan_cuentas()

    def crear_plan_cuenta(self, datos: PlanCuentaCreate) -> PlanCuenta:
        if self.repo.get_plan_codigo(datos.codigo):
            raise ConflictoError("El código de cuenta ya existe", "codigo")
        return self.repo.save_plan_cuenta(PlanCuenta(**datos.model_dump()))

    def actualizar_plan_cuenta(self, cuenta_id: int, datos: PlanCuentaUpdate) -> PlanCuenta:
        cuenta = self.repo.get_plan_cuenta(cuenta_id)
        if not cuenta:
            raise NoEncontradoError("Cuenta contable no encontrada")
        for campo, valor in datos.model_dump(exclude_unset=True).items():
            setattr(cuenta, campo, valor)
        return self.repo.save_plan_cuenta(cuenta)

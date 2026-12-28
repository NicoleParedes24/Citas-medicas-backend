from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_permission
from app.core.response import ResponseRest, success_response
from app.modules.configuracion.schemas import (EstadoUsuarioUpdate, LoginRequest, PerfilCreate,
    PerfilResponse, PerfilUsuarioUpdate, PermisoCreate, PermisosAsignar, PermisoResponse,
    PlanCuentaCreate, PlanCuentaResponse, PlanCuentaUpdate, TokenResponse, UsuarioCreate,
    UsuarioResponse, UsuarioUpdate)
from app.modules.configuracion.service import ConfiguracionService

router = APIRouter(tags=["Configuración"])
auth_router = APIRouter(prefix="/auth", tags=["Autenticación"])


@auth_router.post("/login", response_model=ResponseRest, summary="Iniciar sesión")
def login(datos: LoginRequest, db: Session = Depends(get_db)):
    return success_response({"access_token": ConfiguracionService(db).login(datos.username, datos.password), "token_type": "bearer"})


@router.get("/usuarios", response_model=ResponseRest, summary="Listar usuarios")
def listar_usuarios(_: dict = Depends(require_permission("usuarios", "listar")), db: Session = Depends(get_db)):
    return success_response([UsuarioResponse.model_validate(x) for x in ConfiguracionService(db).listar_usuarios()])


@router.post("/usuarios", response_model=ResponseRest, status_code=status.HTTP_201_CREATED, summary="Crear usuario")
def crear_usuario(datos: UsuarioCreate, _: dict = Depends(require_permission("usuarios", "crear")), db: Session = Depends(get_db)):
    return success_response(UsuarioResponse.model_validate(ConfiguracionService(db).crear_usuario(datos)))


@router.get("/usuarios/{usuario_id}", response_model=ResponseRest, summary="Consultar usuario")
def ver_usuario(usuario_id: int, _: dict = Depends(require_permission("usuarios", "ver")), db: Session = Depends(get_db)):
    return success_response(UsuarioResponse.model_validate(ConfiguracionService(db).ver_usuario(usuario_id)))


@router.put("/usuarios/{usuario_id}", response_model=ResponseRest, summary="Modificar usuario")
def actualizar_usuario(usuario_id: int, datos: UsuarioUpdate, _: dict = Depends(require_permission("usuarios", "actualizar")), db: Session = Depends(get_db)):
    return success_response(UsuarioResponse.model_validate(ConfiguracionService(db).actualizar_usuario(usuario_id, datos)))


@router.patch("/usuarios/{usuario_id}/estado", response_model=ResponseRest, summary="Activar o desactivar usuario")
def cambiar_estado(usuario_id: int, datos: EstadoUsuarioUpdate, _: dict = Depends(require_permission("usuarios", "estado")), db: Session = Depends(get_db)):
    return success_response(UsuarioResponse.model_validate(ConfiguracionService(db).cambiar_estado(usuario_id, datos.activo)))


@router.put("/usuarios/{usuario_id}/perfil", response_model=ResponseRest, summary="Asignar perfil a usuario")
def asignar_perfil(usuario_id: int, datos: PerfilUsuarioUpdate, _: dict = Depends(require_permission("usuarios", "asignar_perfil")), db: Session = Depends(get_db)):
    return success_response(UsuarioResponse.model_validate(ConfiguracionService(db).asignar_perfil(usuario_id, datos.perfil_id)))


@router.get("/perfiles", response_model=ResponseRest, summary="Listar perfiles")
def listar_perfiles(_: dict = Depends(require_permission("perfiles", "listar")), db: Session = Depends(get_db)):
    return success_response([PerfilResponse.model_validate(x) for x in ConfiguracionService(db).listar_perfiles()])


@router.post("/perfiles", response_model=ResponseRest, status_code=status.HTTP_201_CREATED, summary="Crear perfil")
def crear_perfil(datos: PerfilCreate, _: dict = Depends(require_permission("perfiles", "crear")), db: Session = Depends(get_db)):
    return success_response(PerfilResponse.model_validate(ConfiguracionService(db).crear_perfil(datos)))


@router.put("/perfiles/{perfil_id}/permisos", response_model=ResponseRest, summary="Asignar permisos al perfil")
def asignar_permisos(perfil_id: int, datos: PermisosAsignar, _: dict = Depends(require_permission("perfiles", "asignar_permisos")), db: Session = Depends(get_db)):
    return success_response(PerfilResponse.model_validate(ConfiguracionService(db).asignar_permisos(perfil_id, datos.permiso_ids)))


@router.get("/permisos", response_model=ResponseRest, summary="Listar permisos")
def listar_permisos(_: dict = Depends(require_permission("permisos", "listar")), db: Session = Depends(get_db)):
    return success_response([PermisoResponse.model_validate(x) for x in ConfiguracionService(db).listar_permisos()])


@router.post("/permisos", response_model=ResponseRest, status_code=status.HTTP_201_CREATED, summary="Crear permiso")
def crear_permiso(datos: PermisoCreate, _: dict = Depends(require_permission("permisos", "crear")), db: Session = Depends(get_db)):
    return success_response(PermisoResponse.model_validate(ConfiguracionService(db).crear_permiso(datos)))


@router.get("/plan-cuentas", response_model=ResponseRest, summary="Listar cuentas contables")
def listar_plan_cuentas(_: dict = Depends(require_permission("plan-cuentas", "listar")), db: Session = Depends(get_db)):
    return success_response([PlanCuentaResponse.model_validate(x) for x in ConfiguracionService(db).listar_plan_cuentas()])


@router.post("/plan-cuentas", response_model=ResponseRest, status_code=status.HTTP_201_CREATED, summary="Crear cuenta contable")
def crear_plan_cuenta(datos: PlanCuentaCreate, _: dict = Depends(require_permission("plan-cuentas", "crear")), db: Session = Depends(get_db)):
    return success_response(PlanCuentaResponse.model_validate(ConfiguracionService(db).crear_plan_cuenta(datos)))


@router.put("/plan-cuentas/{cuenta_id}", response_model=ResponseRest, summary="Modificar cuenta contable")
def actualizar_plan_cuenta(cuenta_id: int, datos: PlanCuentaUpdate, _: dict = Depends(require_permission("plan-cuentas", "actualizar")), db: Session = Depends(get_db)):
    return success_response(PlanCuentaResponse.model_validate(ConfiguracionService(db).actualizar_plan_cuenta(cuenta_id, datos)))

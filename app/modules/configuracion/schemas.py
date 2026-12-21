from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PerfilCreate(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)
    descripcion: str | None = Field(default=None, max_length=255)


class PerfilResponse(ORMModel):
    id: int
    nombre: str
    descripcion: str | None


class PermisoCreate(BaseModel):
    recurso: str = Field(min_length=1, max_length=100)
    accion: str = Field(min_length=1, max_length=50)


class PermisoResponse(ORMModel):
    id: int
    recurso: str
    accion: str


class PermisosAsignar(BaseModel):
    permiso_ids: list[int]


class UsuarioCreate(BaseModel):
    username: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=8, max_length=128)
    email: EmailStr
    perfil_id: int | None = None


class UsuarioUpdate(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=80)
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)


class EstadoUsuarioUpdate(BaseModel):
    activo: bool


class PerfilUsuarioUpdate(BaseModel):
    perfil_id: int


class UsuarioResponse(ORMModel):
    id: int
    perfil_id: int | None
    username: str
    email: EmailStr
    activo: bool


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PlanCuentaCreate(BaseModel):
    codigo: str = Field(min_length=1, max_length=30)
    nombre: str = Field(min_length=1, max_length=150)
    tipo: str = Field(min_length=1, max_length=50)
    es_imputable: bool = True


class PlanCuentaUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=150)
    tipo: str | None = Field(default=None, min_length=1, max_length=50)
    es_imputable: bool | None = None


class PlanCuentaResponse(ORMModel):
    id: int
    codigo: str
    nombre: str
    tipo: str
    es_imputable: bool

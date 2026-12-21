from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.database import init_models
from app.core.exceptions import registrar_manejadores
from app.core.response import ResponseRest, success_response
from app.modules.certificados.controller import router as certificados_router
from app.modules.citas.controller import public_router as citas_public_router
from app.modules.citas.controller import router as citas_router
from app.modules.colaboradores.controller import router as colaboradores_router
from app.modules.configuracion.controller import auth_router, router as configuracion_router
from app.modules.consultas.controller import router as consultas_router
from app.modules.finanzas.controller import router as finanzas_router
from app.modules.pacientes.controller import router as pacientes_router
from app.modules.reportes.controller import router as reportes_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_models()
    yield


app = FastAPI(title="Sistema de Gestión de Citas Médicas", version="0.1.0", lifespan=lifespan)
registrar_manejadores(app)

app.include_router(auth_router)
app.include_router(configuracion_router)
app.include_router(pacientes_router)
app.include_router(colaboradores_router)
app.include_router(citas_router)
app.include_router(citas_public_router)
app.include_router(consultas_router)
app.include_router(certificados_router)
app.include_router(finanzas_router)
app.include_router(reportes_router)


@app.get("/health", tags=["Sistema"], response_model=ResponseRest, summary="Comprobar estado del backend")
def health() -> ResponseRest:
    return success_response({"status": "ok"})

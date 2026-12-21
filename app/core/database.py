from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


class Base(DeclarativeBase):
    pass


engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_models() -> None:
    # Importar explícitamente registra las tablas en Base.metadata.
    from app.modules.certificados import models as certificados_models
    from app.modules.citas import models as citas_models
    from app.modules.colaboradores import models as colaboradores_models
    from app.modules.configuracion import models as configuracion_models
    from app.modules.consultas import models as consultas_models
    from app.modules.finanzas import models as finanzas_models
    from app.modules.pacientes import models as pacientes_models

    _ = (configuracion_models, pacientes_models, colaboradores_models, citas_models,
         consultas_models, certificados_models, finanzas_models)
    Base.metadata.create_all(bind=engine)

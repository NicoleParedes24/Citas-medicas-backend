from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.certificados.models import Certificado


class CertificadosRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, certificado_id: int) -> Certificado | None:
        return self.db.get(Certificado, certificado_id)

    def listar_por_consulta(self, consulta_id: int) -> list[Certificado]:
        stmt = (
            select(Certificado)
            .where(Certificado.consulta_id == consulta_id)
            .order_by(Certificado.fecha_emision.desc())
        )
        return list(self.db.scalars(stmt))

    def guardar(self, certificado: Certificado) -> Certificado:
        self.db.add(certificado)
        self.db.commit()
        self.db.refresh(certificado)
        return certificado

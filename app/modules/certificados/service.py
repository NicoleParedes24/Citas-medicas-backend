import base64
import io
from datetime import datetime, timezone

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib import colors
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictoError, NoEncontradoError
from app.modules.certificados.models import Certificado
from app.modules.certificados.repository import CertificadosRepository
from app.modules.certificados.schemas import CertificadoCreate
from app.modules.colaboradores.models import Colaborador
from app.modules.consultas.models import Consulta, EstadoConsulta
from app.modules.pacientes.models import Paciente


class CertificadosService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = CertificadosRepository(db)

    # ---- utilidades internas ----

    def _get_consulta(self, consulta_id: int) -> Consulta:
        consulta = self.db.get(Consulta, consulta_id)
        if not consulta:
            raise NoEncontradoError("Consulta no encontrada")
        return consulta

    def _get_paciente(self, paciente_id: int) -> Paciente:
        paciente = self.db.get(Paciente, paciente_id)
        if not paciente:
            raise NoEncontradoError("Paciente no encontrado")
        return paciente

    def _get_colaborador(self, colaborador_id: int) -> Colaborador:
        colaborador = self.db.get(Colaborador, colaborador_id)
        if not colaborador:
            raise NoEncontradoError("Colaborador (médico) no encontrado")
        return colaborador

    def _generar_pdf(
        self,
        tipo: str,
        descripcion: str | None,
        consulta: Consulta,
        paciente: Paciente,
        colaborador: Colaborador,
    ) -> str:
        """Genera el PDF con ReportLab y retorna su contenido codificado en base64."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=2 * cm,
            rightMargin=2 * cm,
            topMargin=2 * cm,
            bottomMargin=2 * cm,
        )

        styles = getSampleStyleSheet()
        titulo_style = ParagraphStyle(
            "titulo",
            parent=styles["Heading1"],
            fontSize=14,
            spaceAfter=10,
            alignment=1,  # centrado
        )
        normal = styles["Normal"]
        normal.fontSize = 10
        normal.leading = 14

        elementos = []

        # Título
        elementos.append(Paragraph("CERTIFICADO MÉDICO", titulo_style))
        elementos.append(Paragraph(tipo.upper(), titulo_style))
        elementos.append(Spacer(1, 0.5 * cm))

        # Datos del médico
        especialidad = colaborador.especialidad.nombre if colaborador.especialidad else "Medicina General"
        elementos.append(Paragraph(
            f"<b>Dr./Dra.</b> {colaborador.nombres} {colaborador.apellidos} &nbsp;&nbsp; "
            f"<b>Especialidad:</b> {especialidad}",
            normal,
        ))
        elementos.append(Spacer(1, 0.3 * cm))

        # Datos del paciente
        fecha_nac = paciente.fecha_nacimiento.strftime("%d/%m/%Y") if paciente.fecha_nacimiento else "No registrada"
        datos_paciente = [
            ["Paciente:", f"{paciente.nombres} {paciente.apellidos}"],
            ["Cédula:", paciente.cedula],
            ["Fecha de nacimiento:", fecha_nac],
            ["Sexo:", paciente.sexo or "No registrado"],
        ]
        tabla = Table(datos_paciente, colWidths=[5 * cm, 12 * cm])
        tabla.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
        ]))
        elementos.append(tabla)
        elementos.append(Spacer(1, 0.5 * cm))

        # Datos de la consulta
        elementos.append(Paragraph("<b>Información de la consulta</b>", normal))
        elementos.append(Spacer(1, 0.2 * cm))

        fecha_consulta = consulta.fecha_inicio.strftime("%d/%m/%Y %H:%M") if consulta.fecha_inicio else "—"
        datos_consulta = [
            ["Fecha:", fecha_consulta],
            ["Motivo:", consulta.motivo or "—"],
            ["Diagnóstico:", consulta.diagnostico or "—"],
            ["Tratamiento:", consulta.tratamiento or "—"],
        ]
        tabla2 = Table(datos_consulta, colWidths=[5 * cm, 12 * cm])
        tabla2.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
        ]))
        elementos.append(tabla2)
        elementos.append(Spacer(1, 0.5 * cm))

        # Descripción adicional del certificado
        if descripcion:
            elementos.append(Paragraph("<b>Observaciones:</b>", normal))
            elementos.append(Spacer(1, 0.2 * cm))
            elementos.append(Paragraph(descripcion, normal))
            elementos.append(Spacer(1, 0.5 * cm))

        # Fecha de emisión y firma
        fecha_emision = datetime.now(timezone.utc).strftime("%d/%m/%Y")
        elementos.append(Spacer(1, 1 * cm))
        elementos.append(Paragraph(f"Fecha de emisión: {fecha_emision}", normal))
        elementos.append(Spacer(1, 1.5 * cm))
        elementos.append(Paragraph(
            f"_______________________________<br/>"
            f"Dr./Dra. {colaborador.nombres} {colaborador.apellidos}<br/>"
            f"{especialidad}",
            normal,
        ))

        doc.build(elementos)
        buffer.seek(0)
        return base64.b64encode(buffer.read()).decode("utf-8")

    # ---- operaciones públicas ----

    def crear(self, consulta_id: int, datos: CertificadoCreate) -> Certificado:
        consulta = self._get_consulta(consulta_id)

        if consulta.estado != EstadoConsulta.FINALIZADA:
            raise ConflictoError(
                "Solo se pueden emitir certificados de consultas finalizadas"
            )

        paciente = self._get_paciente(consulta.paciente_id)
        colaborador = self._get_colaborador(consulta.colaborador_id)

        pdf_b64 = self._generar_pdf(
            tipo=datos.tipo,
            descripcion=datos.descripcion,
            consulta=consulta,
            paciente=paciente,
            colaborador=colaborador,
        )

        certificado = Certificado(
            consulta_id=consulta_id,
            tipo=datos.tipo,
            descripcion=datos.descripcion,
            contenido_pdf=pdf_b64,
            fecha_emision=datetime.now(timezone.utc),
        )
        return self.repo.guardar(certificado)

    def ver(self, certificado_id: int) -> Certificado:
        certificado = self.repo.get(certificado_id)
        if not certificado:
            raise NoEncontradoError("Certificado no encontrado")
        return certificado

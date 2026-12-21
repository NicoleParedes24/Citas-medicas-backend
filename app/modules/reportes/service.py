from datetime import date
from decimal import Decimal
from io import BytesIO
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.core.exceptions import ReglaNegocioError
from app.modules.configuracion.service import ConfiguracionService
from app.modules.finanzas.service import FinanzasService
from app.modules.pacientes.service import PacientesService
from app.modules.reportes.repository import ReportesRepository
from app.modules.reportes.schemas import (
    ComprobanteResumenItem,
    ResumenComprobantesResponse,
)

CERO = Decimal("0.00")
PDF_MEDIA_TYPE = "application/pdf"
XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class ReportesService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ReportesRepository(db)
        self.pacientes_service = PacientesService(db)
        self.finanzas_service = FinanzasService(db)
        self.config_service = ConfiguracionService(db)

    # ---- Utilidades ----
    @staticmethod
    def _validar_rango(desde: date, hasta: date) -> None:
        if desde > hasta:
            raise ReglaNegocioError("La fecha 'desde' no puede ser mayor que 'hasta'", "desde")

    @staticmethod
    def _moneda(valor: Decimal | float | str | None) -> str:
        if valor is None:
            return "$ 0.00"
        return f"$ {Decimal(str(valor)):,.2f}"

    @staticmethod
    def _texto(valor) -> str:
        return "" if valor is None else str(valor).strip()

    @classmethod
    def _parrafo(cls, texto, estilo) -> Paragraph:
        contenido = escape(cls._texto(texto)).replace("\n", "<br/>")
        return Paragraph(contenido or "-", estilo)

    @staticmethod
    def _estilo_cabecera() -> TableStyle:
        return TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B7C9D9")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F7FA")]),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )

    @staticmethod
    def _construir_pdf(elementos: list, paginasize=A4, titulo: str = "") -> bytes:
        buffer = BytesIO()
        documento = SimpleDocTemplate(
            buffer,
            pagesize=paginasize,
            leftMargin=1.8 * cm,
            rightMargin=1.8 * cm,
            topMargin=1.8 * cm,
            bottomMargin=1.8 * cm,
            title=titulo,
        )

        def pie_pagina(canvas, doc):
            canvas.saveState()
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(colors.grey)
            canvas.drawRightString(doc.pagesize[0] - 1.8 * cm, 1 * cm, f"Página {doc.page}")
            canvas.restoreState()

        documento.build(elementos, onFirstPage=pie_pagina, onLaterPages=pie_pagina)
        return buffer.getvalue()

    def _estilos(self) -> dict[str, ParagraphStyle]:
        base = getSampleStyleSheet()
        return {
            "titulo": ParagraphStyle(
                "TituloReporte", parent=base["Title"], fontSize=18, spaceAfter=4, textColor=colors.HexColor("#1F4E79")
            ),
            "subtitulo": ParagraphStyle(
                "SubtituloReporte", parent=base["Normal"], fontSize=9, textColor=colors.grey, spaceAfter=14
            ),
            "seccion": ParagraphStyle(
                "SeccionReporte",
                parent=base["Heading2"],
                fontSize=11.5,
                spaceBefore=12,
                spaceAfter=5,
                textColor=colors.HexColor("#1F4E79"),
            ),
            "normal": ParagraphStyle("NormalReporte", parent=base["Normal"], fontSize=9.5, leading=13, spaceAfter=3),
            "pequeno": ParagraphStyle("PequenoReporte", parent=base["Normal"], fontSize=8.5, leading=11),
            "celda": ParagraphStyle("CeldaReporte", parent=base["Normal"], fontSize=8.2, leading=10.5),
            "celda_cabecera": ParagraphStyle(
                "CeldaCabeceraReporte",
                parent=base["Normal"],
                fontSize=8.2,
                leading=10.5,
                textColor=colors.white,
                fontName="Helvetica-Bold",
            ),
        }

    # ---- Historia clínica ----
    def historia_clinica(self, paciente_id: int) -> tuple[bytes, str, str]:
        paciente = self.pacientes_service.ver(paciente_id)
        evolucion = self.repo.obtener_evolucion(paciente_id)
        estilos = self._estilos()
        elementos: list = [
            Paragraph("Historia Clínica", estilos["titulo"]),
            Paragraph("Sistema de Gestión de Citas Médicas", estilos["subtitulo"]),
        ]

        datos_paciente = [
            ["Paciente", f"{paciente.nombres} {paciente.apellidos}"],
            ["Cédula", paciente.cedula],
            ["Fecha de nacimiento", paciente.fecha_nacimiento.isoformat() if paciente.fecha_nacimiento else "-"],
            ["Sexo", paciente.sexo or "-"],
            ["Teléfono", paciente.telefono or "-"],
            ["Email", paciente.email or "-"],
            ["Dirección", paciente.direccion or "-"],
        ]
        tabla_paciente = Table(
            [
                [Paragraph(f"<b>{escape(etiqueta)}</b>", estilos["celda"]), self._parrafo(valor, estilos["celda"])]
                for etiqueta, valor in datos_paciente
            ],
            colWidths=[4.2 * cm, 12.2 * cm],
        )
        tabla_paciente.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EAF1F7")),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B7C9D9")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elementos.extend(
            [
                tabla_paciente,
                Spacer(1, 8),
                Paragraph(f"Evolución clínica ({len(evolucion)} consulta(s))", estilos["seccion"]),
            ]
        )

        if not evolucion:
            elementos.append(
                Paragraph("El paciente no registra consultas en su historia clínica.", estilos["normal"])
            )
        else:
            for indice, consulta in enumerate(evolucion, start=1):
                encabezado = f"Consulta {indice}"
                if consulta.get("fecha"):
                    encabezado += f" — {consulta['fecha']}"
                if consulta.get("estado"):
                    encabezado += f" ({consulta['estado']})"
                elementos.append(Paragraph(escape(encabezado), estilos["seccion"]))

                filas = []
                if consulta.get("medico"):
                    filas.append(["Médico", consulta["medico"]])
                filas.append(["Síntomas", consulta.get("sintomas") or "-"])
                filas.append(["Diagnóstico", consulta.get("diagnostico") or "-"])
                filas.append(["Tratamiento", consulta.get("tratamiento") or "-"])

                prescripciones = consulta.get("prescripciones") or []
                if prescripciones:
                    lineas = []
                    for item in prescripciones:
                        partes = [
                            item.get("medicamento"),
                            item.get("dosis"),
                            item.get("frecuencia"),
                            item.get("duracion"),
                            item.get("cantidad"),
                            item.get("indicaciones"),
                        ]
                        texto = " - ".join(self._texto(p) for p in partes if self._texto(p))
                        if texto:
                            lineas.append(f"- {texto}")
                    filas.append(["Prescripciones", "\n".join(lineas) or "-"])
                else:
                    filas.append(["Prescripciones", "Sin prescripciones registradas"])

                ordenes = consulta.get("ordenes") or []
                if ordenes:
                    lineas = []
                    for item in ordenes:
                        partes = [item.get("tipo_examen"), item.get("descripcion"), item.get("estado")]
                        texto = " - ".join(self._texto(p) for p in partes if self._texto(p))
                        if texto:
                            lineas.append(f"- {texto}")
                    filas.append(["Órdenes de examen", "\n".join(lineas) or "-"])
                else:
                    filas.append(["Órdenes de examen", "Sin órdenes registradas"])

                tabla = Table(
                    [
                        [Paragraph(f"<b>{escape(etiqueta)}</b>", estilos["celda"]), self._parrafo(valor, estilos["celda"])]
                        for etiqueta, valor in filas
                    ],
                    colWidths=[3.8 * cm, 12.6 * cm],
                )
                tabla.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F3F7FA")),
                            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B7C9D9")),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 5),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                            ("TOPPADDING", (0, 0), (-1, -1), 4),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                        ]
                    )
                )
                elementos.extend([tabla, Spacer(1, 6)])

        contenido = self._construir_pdf(elementos, titulo="Historia Clínica")
        return contenido, PDF_MEDIA_TYPE, f"historia_clinica_{paciente.cedula}.pdf"

    # ---- Libro diario ----
    def _datos_libro_diario(self, desde: date, hasta: date) -> tuple[list[dict], Decimal, Decimal]:
        asientos = self.repo.listar_asientos(desde, hasta)
        cuentas = {cuenta.id: cuenta for cuenta in self.config_service.listar_plan_cuentas()}
        filas: list[dict] = []
        total_debe = CERO
        total_haber = CERO
        for asiento in asientos:
            total_debe += Decimal(asiento.total_debe)
            total_haber += Decimal(asiento.total_haber)
            if asiento.partidas:
                for partida in asiento.partidas:
                    cuenta = cuentas.get(partida.plan_cuenta_id)
                    nombre_cuenta = f"{cuenta.codigo} - {cuenta.nombre}" if cuenta else str(partida.plan_cuenta_id)
                    filas.append(
                        {
                            "fecha": asiento.fecha,
                            "numero": asiento.numero,
                            "descripcion": partida.descripcion or asiento.descripcion,
                            "cuenta": nombre_cuenta,
                            "debe": Decimal(partida.debe),
                            "haber": Decimal(partida.haber),
                        }
                    )
            else:
                filas.append(
                    {
                        "fecha": asiento.fecha,
                        "numero": asiento.numero,
                        "descripcion": asiento.descripcion,
                        "cuenta": "",
                        "debe": Decimal(asiento.total_debe),
                        "haber": Decimal(asiento.total_haber),
                    }
                )
        return filas, total_debe, total_haber

    def libro_diario(self, desde: date, hasta: date, formato: str = "pdf") -> tuple[bytes, str, str]:
        self._validar_rango(desde, hasta)
        filas, total_debe, total_haber = self._datos_libro_diario(desde, hasta)
        formato = formato.lower()
        if formato in ("excel", "xlsx"):
            contenido = self._excel_libro_diario(desde, hasta, filas, total_debe, total_haber)
            return contenido, XLSX_MEDIA_TYPE, f"libro_diario_{desde}_{hasta}.xlsx"
        contenido = self._pdf_libro_diario(desde, hasta, filas, total_debe, total_haber)
        return contenido, PDF_MEDIA_TYPE, f"libro_diario_{desde}_{hasta}.pdf"

    def _pdf_libro_diario(
        self,
        desde: date,
        hasta: date,
        filas: list[dict],
        total_debe: Decimal,
        total_haber: Decimal,
    ) -> bytes:
        estilos = self._estilos()
        elementos: list = [
            Paragraph("Libro Diario", estilos["titulo"]),
            Paragraph(f"Desde {desde.isoformat()} hasta {hasta.isoformat()}", estilos["subtitulo"]),
        ]
        cabecera = [
            Paragraph("Fecha", estilos["celda_cabecera"]),
            Paragraph("N° Asiento", estilos["celda_cabecera"]),
            Paragraph("Descripción", estilos["celda_cabecera"]),
            Paragraph("Cuenta", estilos["celda_cabecera"]),
            Paragraph("Debe", estilos["celda_cabecera"]),
            Paragraph("Haber", estilos["celda_cabecera"]),
        ]
        datos = [cabecera]
        for fila in filas:
            fecha = fila["fecha"].strftime("%Y-%m-%d %H:%M") if hasattr(fila["fecha"], "strftime") else str(fila["fecha"])
            datos.append(
                [
                    Paragraph(escape(fecha), estilos["celda"]),
                    Paragraph(escape(fila["numero"]), estilos["celda"]),
                    Paragraph(escape(fila["descripcion"]), estilos["celda"]),
                    Paragraph(escape(fila["cuenta"]), estilos["celda"]),
                    self._moneda(fila["debe"]),
                    self._moneda(fila["haber"]),
                ]
            )
        if not filas:
            datos.append(
                [
                    Paragraph("-", estilos["celda"]),
                    "",
                    Paragraph("No hay asientos contables en el rango de fechas.", estilos["celda"]),
                    "",
                    "",
                    "",
                ]
            )
        datos.append(["", "", "", Paragraph("<b>TOTAL</b>", estilos["celda"]), self._moneda(total_debe), self._moneda(total_haber)])

        tabla = Table(
            datos,
            colWidths=[2.7 * cm, 2.6 * cm, 8.0 * cm, 6.4 * cm, 3.0 * cm, 3.0 * cm],
            repeatRows=1,
        )
        estilo = self._estilo_cabecera()
        estilo.add("ALIGN", (4, 1), (5, -1), "RIGHT")
        estilo.add("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold")
        estilo.add("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#DCE8F2"))
        tabla.setStyle(estilo)
        elementos.extend([tabla, Spacer(1, 10)])

        cuadrado = "cuadrado" if total_debe == total_haber else "descuadrado"
        elementos.append(
            Paragraph(
                f"<b>Totales:</b> Debe {escape(self._moneda(total_debe))} &nbsp;|&nbsp; "
                f"Haber {escape(self._moneda(total_haber))} &nbsp;|&nbsp; Asiento {cuadrado}",
                estilos["normal"],
            )
        )
        return self._construir_pdf(elementos, paginasize=landscape(A4), titulo="Libro Diario")

    def _excel_libro_diario(
        self,
        desde: date,
        hasta: date,
        filas: list[dict],
        total_debe: Decimal,
        total_haber: Decimal,
    ) -> bytes:
        libro = Workbook()
        hoja = libro.active
        hoja.title = "Libro Diario"
        encabezados = ["Fecha", "N° Asiento", "Descripción", "Cuenta", "Debe", "Haber"]
        hoja.append(encabezados)
        for fila in filas:
            fecha = fila["fecha"].strftime("%Y-%m-%d %H:%M") if hasattr(fila["fecha"], "strftime") else str(fila["fecha"])
            hoja.append(
                [
                    fecha,
                    fila["numero"],
                    fila["descripcion"],
                    fila["cuenta"],
                    float(fila["debe"]),
                    float(fila["haber"]),
                ]
            )
        if not filas:
            hoja.append(["-", "", "No hay asientos contables en el rango de fechas.", "", 0.0, 0.0])
        total_row = hoja.max_row + 1
        hoja.cell(row=total_row, column=4, value="TOTAL")
        hoja.cell(row=total_row, column=5, value=float(total_debe))
        hoja.cell(row=total_row, column=6, value=float(total_haber))

        self._formatear_excel(hoja, total_row, [5, 6])
        for indice, ancho in enumerate([20, 16, 50, 42, 14, 14], start=1):
            hoja.column_dimensions[chr(64 + indice)].width = ancho
        hoja.freeze_panes = "A2"

        segunda = libro.create_sheet("Resumen")
        segunda.append(["Desde", desde.isoformat()])
        segunda.append(["Hasta", hasta.isoformat()])
        segunda.append(["Total Debe", float(total_debe)])
        segunda.append(["Total Haber", float(total_haber)])
        segunda.append(["Cuadrado", "Sí" if total_debe == total_haber else "No"])
        for fila in range(3, 6):
            segunda.cell(row=fila, column=2).number_format = "#,##0.00"
        segunda.column_dimensions["A"].width = 18
        segunda.column_dimensions["B"].width = 24

        buffer = BytesIO()
        libro.save(buffer)
        return buffer.getvalue()

    @staticmethod
    def _formatear_excel(hoja, total_row: int, columnas_moneda: list[int]) -> None:
        cabecera_fill = PatternFill("solid", fgColor="1F4E79")
        cabecera_font = Font(bold=True, color="FFFFFF")
        for celda in hoja[1]:
            celda.fill = cabecera_fill
            celda.font = cabecera_font
            celda.alignment = Alignment(horizontal="center")
        for fila in hoja.iter_rows(min_row=2, max_row=total_row, max_col=hoja.max_column):
            for celda in fila:
                celda.alignment = Alignment(vertical="top", wrap_text=True)
                if celda.column in columnas_moneda:
                    celda.number_format = "#,##0.00"
        for celda in hoja[total_row]:
            celda.font = Font(bold=True)
            celda.fill = PatternFill("solid", fgColor="DCE8F2")

    # ---- Comprobantes ----
    def _construir_resumen(self, desde: date, hasta: date) -> ResumenComprobantesResponse:
        self._validar_rango(desde, hasta)
        items = self.finanzas_service.listar_comprobantes(desde, hasta)
        comprobantes: list[ComprobanteResumenItem] = []
        subtotal = CERO
        iva = CERO
        total = CERO
        for item in items:
            subtotal_item = Decimal(str(item["subtotal"]))
            iva_item = Decimal(str(item["iva"]))
            total_item = Decimal(str(item["total"]))
            subtotal += subtotal_item
            iva += iva_item
            total += total_item
            comprobantes.append(
                ComprobanteResumenItem(
                    id=item["id"],
                    numero=item["numero"],
                    tipo=item["tipo"],
                    fecha_emision=item["fecha_emision"],
                    paciente_id=item["paciente_id"],
                    forma_pago=item["forma_pago"],
                    subtotal=subtotal_item,
                    iva=iva_item,
                    total=total_item,
                    estado=item["estado"],
                )
            )
        return ResumenComprobantesResponse(
            desde=desde,
            hasta=hasta,
            total_comprobantes=len(comprobantes),
            subtotal=subtotal,
            iva=iva,
            total=total,
            comprobantes=comprobantes,
        )

    def resumen_comprobantes(self, desde: date, hasta: date) -> dict:
        return self._construir_resumen(desde, hasta).model_dump(mode="json")

    def exportar_comprobantes(self, desde: date, hasta: date, formato: str) -> tuple[bytes, str, str]:
        resumen = self._construir_resumen(desde, hasta)
        formato = formato.lower()
        if formato in ("excel", "xlsx"):
            contenido = self._excel_comprobantes(resumen)
            return contenido, XLSX_MEDIA_TYPE, f"comprobantes_{desde}_{hasta}.xlsx"
        contenido = self._pdf_comprobantes(resumen)
        return contenido, PDF_MEDIA_TYPE, f"comprobantes_{desde}_{hasta}.pdf"

    def _pdf_comprobantes(self, resumen: ResumenComprobantesResponse) -> bytes:
        estilos = self._estilos()
        elementos: list = [
            Paragraph("Resumen de Comprobantes", estilos["titulo"]),
            Paragraph(f"Desde {resumen.desde.isoformat()} hasta {resumen.hasta.isoformat()}", estilos["subtitulo"]),
        ]
        cabecera = [
            Paragraph("Fecha", estilos["celda_cabecera"]),
            Paragraph("Número", estilos["celda_cabecera"]),
            Paragraph("Tipo", estilos["celda_cabecera"]),
            Paragraph("Paciente", estilos["celda_cabecera"]),
            Paragraph("Pago", estilos["celda_cabecera"]),
            Paragraph("Subtotal", estilos["celda_cabecera"]),
            Paragraph("IVA", estilos["celda_cabecera"]),
            Paragraph("Total", estilos["celda_cabecera"]),
        ]
        datos = [cabecera]
        for comprobante in resumen.comprobantes:
            fecha = comprobante.fecha_emision
            fecha_texto = fecha.strftime("%Y-%m-%d %H:%M") if hasattr(fecha, "strftime") else str(fecha)
            datos.append(
                [
                    Paragraph(escape(fecha_texto), estilos["celda"]),
                    Paragraph(escape(comprobante.numero), estilos["celda"]),
                    Paragraph(escape(comprobante.tipo), estilos["celda"]),
                    str(comprobante.paciente_id),
                    Paragraph(escape(comprobante.forma_pago), estilos["celda"]),
                    self._moneda(comprobante.subtotal),
                    self._moneda(comprobante.iva),
                    self._moneda(comprobante.total),
                ]
            )
        if not resumen.comprobantes:
            datos.append(
                [
                    Paragraph("-", estilos["celda"]),
                    "",
                    "",
                    "",
                    Paragraph("No hay comprobantes en el rango.", estilos["celda"]),
                    "",
                    "",
                    "",
                ]
            )
        datos.append(
            ["", "", "", "", Paragraph("<b>TOTAL</b>", estilos["celda"]), self._moneda(resumen.subtotal), self._moneda(resumen.iva), self._moneda(resumen.total)]
        )
        tabla = Table(
            datos,
            colWidths=[2.9 * cm, 3.1 * cm, 2.0 * cm, 1.7 * cm, 2.4 * cm, 2.3 * cm, 2.0 * cm, 2.3 * cm],
            repeatRows=1,
        )
        estilo = self._estilo_cabecera()
        estilo.add("ALIGN", (5, 1), (7, -1), "RIGHT")
        estilo.add("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold")
        estilo.add("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#DCE8F2"))
        tabla.setStyle(estilo)
        elementos.extend(
            [
                tabla,
                Spacer(1, 10),
                Paragraph(
                    f"<b>Total de comprobantes:</b> {resumen.total_comprobantes} &nbsp;|&nbsp; "
                    f"<b>Subtotal:</b> {escape(self._moneda(resumen.subtotal))} &nbsp;|&nbsp; "
                    f"<b>IVA:</b> {escape(self._moneda(resumen.iva))} &nbsp;|&nbsp; "
                    f"<b>Total:</b> {escape(self._moneda(resumen.total))}",
                    estilos["normal"],
                ),
            ]
        )
        return self._construir_pdf(elementos, paginasize=landscape(A4), titulo="Resumen de Comprobantes")

    def _excel_comprobantes(self, resumen: ResumenComprobantesResponse) -> bytes:
        libro = Workbook()
        hoja = libro.active
        hoja.title = "Comprobantes"
        hoja.append(["Fecha", "Número", "Tipo", "Paciente", "Forma de pago", "Subtotal", "IVA", "Total", "Estado"])
        for comprobante in resumen.comprobantes:
            fecha = comprobante.fecha_emision
            fecha_texto = fecha.strftime("%Y-%m-%d %H:%M") if hasattr(fecha, "strftime") else str(fecha)
            hoja.append(
                [
                    fecha_texto,
                    comprobante.numero,
                    comprobante.tipo,
                    comprobante.paciente_id,
                    comprobante.forma_pago,
                    float(comprobante.subtotal),
                    float(comprobante.iva),
                    float(comprobante.total),
                    comprobante.estado,
                ]
            )
        if not resumen.comprobantes:
            hoja.append(["-", "", "", "", "No hay comprobantes en el rango.", 0.0, 0.0, 0.0, ""])
        total_row = hoja.max_row + 1
        hoja.cell(row=total_row, column=5, value="TOTAL")
        hoja.cell(row=total_row, column=6, value=float(resumen.subtotal))
        hoja.cell(row=total_row, column=7, value=float(resumen.iva))
        hoja.cell(row=total_row, column=8, value=float(resumen.total))
        self._formatear_excel(hoja, total_row, [6, 7, 8])
        for indice, ancho in enumerate([20, 18, 14, 12, 18, 14, 14, 14, 14], start=1):
            hoja.column_dimensions[chr(64 + indice)].width = ancho
        hoja.freeze_panes = "A2"

        segunda = libro.create_sheet("Resumen")
        segunda.append(["Desde", resumen.desde.isoformat()])
        segunda.append(["Hasta", resumen.hasta.isoformat()])
        segunda.append(["Total comprobantes", resumen.total_comprobantes])
        segunda.append(["Subtotal", float(resumen.subtotal)])
        segunda.append(["IVA", float(resumen.iva)])
        segunda.append(["Total", float(resumen.total)])
        for fila in range(4, 7):
            segunda.cell(row=fila, column=2).number_format = "#,##0.00"
        segunda.column_dimensions["A"].width = 22
        segunda.column_dimensions["B"].width = 24

        buffer = BytesIO()
        libro.save(buffer)
        return buffer.getvalue()

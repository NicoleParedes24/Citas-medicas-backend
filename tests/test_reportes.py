import os
from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("SECRET_KEY", "test-secret-key-reportes-32-bytes-minimum")
os.environ.setdefault("IVA_RATE", "0.15")

from app.core.database import Base, get_db  # noqa: E402
from app.core.security import create_access_token  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.colaboradores.models import Colaborador  # noqa: E402
from app.modules.configuracion.models import PlanCuenta, Usuario  # noqa: E402
from app.modules.pacientes.models import Paciente  # noqa: E402
from app.modules.reportes.repository import ReportesRepository  # noqa: E402


@pytest.fixture()
def contexto():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    with TestingSession() as db:
        usuario = Usuario(
            username="jose_reportes",
            email="jose_reportes@test.local",
            password_hash="hash-dummy",
            activo=True,
        )
        cuentas = [
            PlanCuenta(codigo="1.1", nombre="Caja", tipo="ACTIVO", es_imputable=True),
            PlanCuenta(codigo="2.1", nombre="IVA por pagar", tipo="PASIVO", es_imputable=True),
            PlanCuenta(codigo="4.1", nombre="Ingresos por servicios", tipo="INGRESO", es_imputable=True),
            PlanCuenta(codigo="5.1", nombre="Gastos operativos", tipo="GASTO", es_imputable=True),
        ]
        paciente = Paciente(cedula="0102030405", nombres="Carlos", apellidos="Mendoza")
        medico = Colaborador(cedula="0908070605", nombres="Dra. Elena", apellidos="Vera", tipo="MEDICO")
        db.add_all([usuario, *cuentas, paciente, medico])
        db.commit()
        ids = {
            "usuario_id": usuario.id,
            "paciente_id": paciente.id,
            "medico_id": medico.id,
        }

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    token = create_access_token(str(ids["usuario_id"]), {"username": "jose_reportes", "permisos": []})
    headers = {"Authorization": f"Bearer {token}"}
    client = TestClient(app)
    yield {
        "client": client,
        "headers": headers,
        "session_factory": TestingSession,
        "engine": engine,
        "ids": ids,
    }
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def _crear_tablas_consultas(engine):
    with engine.begin() as conn:
        conn.exec_driver_sql(
            "CREATE TABLE historia_clinica (id INTEGER PRIMARY KEY, paciente_id INTEGER)"
        )
        conn.exec_driver_sql(
            "CREATE TABLE consulta ("
            "id INTEGER PRIMARY KEY, historia_clinica_id INTEGER, cita_id INTEGER, "
            "colaborador_id INTEGER, fecha_consulta DATETIME, sintomas TEXT, "
            "diagnostico TEXT, tratamiento TEXT, estado VARCHAR(20))"
        )
        conn.exec_driver_sql(
            "CREATE TABLE prescripcion ("
            "id INTEGER PRIMARY KEY, consulta_id INTEGER, medicamento VARCHAR(120), "
            "dosis VARCHAR(80), frecuencia VARCHAR(80), duracion VARCHAR(80), indicaciones TEXT)"
        )
        conn.exec_driver_sql(
            "CREATE TABLE orden_examen ("
            "id INTEGER PRIMARY KEY, consulta_id INTEGER, tipo_examen VARCHAR(120), "
            "descripcion TEXT, estado VARCHAR(20))"
        )


def test_historia_clinica_pdf_sin_consultas_y_paciente_inexistente(contexto):
    client, headers, paciente_id = contexto["client"], contexto["headers"], contexto["ids"]["paciente_id"]
    assert client.get(f"/reportes/historia-clinica/{paciente_id}").status_code in (401, 403)

    r = client.get(f"/reportes/historia-clinica/{paciente_id}", headers=headers)
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("application/pdf")
    assert r.content.startswith(b"%PDF")
    assert "historia_clinica_0102030405.pdf" in r.headers["content-disposition"]

    assert client.get("/reportes/historia-clinica/9999", headers=headers).status_code == 404


def test_historia_clinica_incluye_evolucion(contexto):
    engine, session_factory = contexto["engine"], contexto["session_factory"]
    paciente_id, medico_id = contexto["ids"]["paciente_id"], contexto["ids"]["medico_id"]
    _crear_tablas_consultas(engine)
    with engine.begin() as conn:
        conn.exec_driver_sql("INSERT INTO historia_clinica (id, paciente_id) VALUES (1, ?)", (paciente_id,))
        conn.exec_driver_sql(
            "INSERT INTO consulta (id, historia_clinica_id, colaborador_id, fecha_consulta, sintomas, diagnostico, tratamiento, estado) "
            "VALUES (1, 1, ?, '2026-01-15 10:30:00', 'Dolor de cabeza', 'Migraña', 'Reposo', 'FINALIZADA')",
            (medico_id,),
        )
        conn.exec_driver_sql(
            "INSERT INTO prescripcion (id, consulta_id, medicamento, dosis, frecuencia, duracion, indicaciones) "
            "VALUES (1, 1, 'Ibuprofeno', '400 mg', 'Cada 8 horas', '3 días', 'Con alimentos')"
        )
        conn.exec_driver_sql(
            "INSERT INTO orden_examen (id, consulta_id, tipo_examen, descripcion, estado) "
            "VALUES (1, 1, 'Hemograma', 'Ayuno de 8 horas', 'PENDIENTE')"
        )

    with session_factory() as db:
        evolucion = ReportesRepository(db).obtener_evolucion(paciente_id)
    assert len(evolucion) == 1
    consulta = evolucion[0]
    assert consulta["medico"] == "Dra. Elena Vera"
    assert consulta["sintomas"] == "Dolor de cabeza"
    assert consulta["diagnostico"] == "Migraña"
    assert consulta["tratamiento"] == "Reposo"
    assert consulta["estado"] == "FINALIZADA"
    assert consulta["prescripciones"][0]["medicamento"] == "Ibuprofeno"
    assert consulta["ordenes"][0]["tipo_examen"] == "Hemograma"

    r = contexto["client"].get(f"/reportes/historia-clinica/{paciente_id}", headers=contexto["headers"])
    assert r.status_code == 200
    assert r.content.startswith(b"%PDF")


def _emitir_comprobante(contexto):
    client, headers, paciente_id = contexto["client"], contexto["headers"], contexto["ids"]["paciente_id"]
    caja = client.post("/cajas/abrir", json={"saldo_inicial": "50.00"}, headers=headers)
    assert caja.status_code == 201, caja.text
    comprobante = client.post(
        "/comprobantes",
        json={
            "paciente_id": paciente_id,
            "detalles": [
                {"descripcion": "Consulta médica", "cantidad": 1, "precio_unitario": "40.00", "grava_iva": True},
                {"descripcion": "Curación", "cantidad": 2, "precio_unitario": "10.00", "grava_iva": False},
            ],
        },
        headers=headers,
    )
    assert comprobante.status_code == 201, comprobante.text
    return comprobante.json()["data"][0]


def _rango():
    hoy = date.today()
    return (hoy - timedelta(days=1)).isoformat(), (hoy + timedelta(days=1)).isoformat()


def test_libro_diario_pdf_excel_y_validaciones(contexto):
    client, headers = contexto["client"], contexto["headers"]
    _emitir_comprobante(contexto)
    desde, hasta = _rango()

    assert client.get(f"/reportes/libro-diario?desde={desde}&hasta={hasta}").status_code in (401, 403)

    r_pdf = client.get(f"/reportes/libro-diario?desde={desde}&hasta={hasta}", headers=headers)
    assert r_pdf.status_code == 200, r_pdf.text
    assert r_pdf.headers["content-type"].startswith("application/pdf")
    assert r_pdf.content.startswith(b"%PDF")

    r_xlsx = client.get(f"/reportes/libro-diario?desde={desde}&hasta={hasta}&formato=excel", headers=headers)
    assert r_xlsx.status_code == 200, r_xlsx.text
    assert "spreadsheetml" in r_xlsx.headers["content-type"]
    libro = load_workbook(BytesIO(r_xlsx.content))
    hoja = libro["Libro Diario"]
    encabezados = [celda.value for celda in hoja[1]]
    assert encabezados == ["Fecha", "N° Asiento", "Descripción", "Cuenta", "Debe", "Haber"]
    # Total row has Debe == Haber == 66.00
    total_row = hoja.max_row
    assert Decimal(str(hoja.cell(row=total_row, column=5).value)) == Decimal("66.00")
    assert Decimal(str(hoja.cell(row=total_row, column=6).value)) == Decimal("66.00")

    # Rango invertido -> 422 y formato inválido -> 422
    assert client.get(f"/reportes/libro-diario?desde={hasta}&hasta={desde}", headers=headers).status_code == 422
    assert client.get(f"/reportes/libro-diario?desde={desde}&hasta={hasta}&formato=word", headers=headers).status_code == 422


def test_resumen_comprobantes_json_pdf_y_excel(contexto):
    client, headers = contexto["client"], contexto["headers"]
    comprobante = _emitir_comprobante(contexto)
    desde, hasta = _rango()

    r = client.get(f"/reportes/comprobantes?desde={desde}&hasta={hasta}", headers=headers)
    assert r.status_code == 200, r.text
    resumen = r.json()["data"][0]
    assert resumen["total_comprobantes"] == 1
    assert Decimal(str(resumen["subtotal"])) == Decimal("60.00")
    assert Decimal(str(resumen["iva"])) == Decimal("6.00")
    assert Decimal(str(resumen["total"])) == Decimal("66.00")
    assert resumen["comprobantes"][0]["numero"] == comprobante["numero"]
    assert resumen["comprobantes"][0]["paciente_id"] == contexto["ids"]["paciente_id"]

    r_pdf = client.get(f"/reportes/comprobantes?desde={desde}&hasta={hasta}&formato=pdf", headers=headers)
    assert r_pdf.status_code == 200
    assert r_pdf.headers["content-type"].startswith("application/pdf")
    assert r_pdf.content.startswith(b"%PDF")

    r_xlsx = client.get(f"/reportes/comprobantes?desde={desde}&hasta={hasta}&formato=xlsx", headers=headers)
    assert r_xlsx.status_code == 200
    libro = load_workbook(BytesIO(r_xlsx.content))
    hoja = libro["Comprobantes"]
    total_row = hoja.max_row
    assert Decimal(str(hoja.cell(row=total_row, column=8).value)) == Decimal("66.00")

    assert client.get(f"/reportes/comprobantes?desde={hasta}&hasta={desde}", headers=headers).status_code == 422
    assert client.get(f"/reportes/comprobantes?desde={desde}&hasta={hasta}").status_code in (401, 403)

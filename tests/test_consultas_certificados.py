import base64
import os
from datetime import date, time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("SECRET_KEY", "test-secret-key-kenneth-32-bytes-minimum")

from app.core.database import Base, get_db          # noqa: E402
from app.core.security import create_access_token   # noqa: E402
from app.main import app                             # noqa: E402
from app.modules.citas.models import Cita, EstadoCita           # noqa: E402
from app.modules.colaboradores.models import Colaborador        # noqa: E402
from app.modules.pacientes.models import Paciente               # noqa: E402

# ----------------------------------------------------------------
# Datos quemados compartidos por todos los tests
# ----------------------------------------------------------------
PACIENTE_CEDULA    = "1712345678"
PACIENTE_NOMBRES   = "Laura"
PACIENTE_APELLIDOS = "Rodríguez"

MEDICO_CEDULA      = "0987654321"
MEDICO_NOMBRES     = "Carlos"
MEDICO_APELLIDOS   = "Mendoza"

CITA_FECHA        = date(2026, 3, 10)
CITA_HORA_INICIO  = time(8, 0)
CITA_HORA_FIN     = time(8, 30)
CITA_MOTIVO       = "Dolor abdominal"

CONSULTA_ANAMNESIS   = "Paciente refiere dolor abdominal de 2 días de evolución"
CONSULTA_DIAGNOSTICO = "Gastritis aguda"
CONSULTA_TRATAMIENTO = "Omeprazol 20mg cada 12 horas por 7 días"

PRESCRIPCION_MEDICAMENTO  = "Omeprazol"
PRESCRIPCION_DOSIS        = "20mg"
PRESCRIPCION_DURACION     = "7 días"
PRESCRIPCION_INSTRUCCIONES = "Tomar en ayunas"

ORDEN_TIPO_EXAMEN  = "Ecografía abdominal"
ORDEN_DESCRIPCION  = "Evaluar posible úlcera gástrica"

CERTIFICADO_TIPO        = "Reposo médico"
CERTIFICADO_DESCRIPCION = "El paciente requiere 3 días de reposo absoluto"

PERMISOS_KENNETH = [
    "consultas:crear",
    "consultas:listar",
    "consultas:ver",
    "consultas:actualizar",
    "consultas:finalizar",
    "certificados:crear",
    "certificados:ver",
]


# ----------------------------------------------------------------
# Fixture: base de datos en memoria + datos quemados precargados
# ----------------------------------------------------------------
@pytest.fixture()
def contexto():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    Base.metadata.create_all(bind=engine)

    with TestingSession() as db:
        paciente = Paciente(
            cedula=PACIENTE_CEDULA,
            nombres=PACIENTE_NOMBRES,
            apellidos=PACIENTE_APELLIDOS,
            fecha_nacimiento=date(1990, 5, 20),
            sexo="Femenino",
        )
        medico = Colaborador(
            cedula=MEDICO_CEDULA,
            nombres=MEDICO_NOMBRES,
            apellidos=MEDICO_APELLIDOS,
            tipo="MEDICO",
        )
        db.add_all([paciente, medico])
        db.flush()

        cita = Cita(
            paciente_id=paciente.id,
            colaborador_id=medico.id,
            fecha=CITA_FECHA,
            hora_inicio=CITA_HORA_INICIO,
            hora_fin=CITA_HORA_FIN,
            motivo=CITA_MOTIVO,
            estado=EstadoCita.PROGRAMADA,
        )
        db.add(cita)
        db.commit()

        ids = {
            "paciente_id": paciente.id,
            "medico_id":   medico.id,
            "cita_id":     cita.id,
        }

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    token = create_access_token("1", {
        "username": "kenneth_test",
        "permisos": PERMISOS_KENNETH,
    })
    headers = {"Authorization": f"Bearer {token}"}

    yield {
        "client":          TestClient(app),
        "headers":         headers,
        "headers_sin_auth": {},
        "ids":             ids,
    }

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


# ================================================================
# BLOQUE 1 — CONSULTAS
# ================================================================

def test_crear_consulta_con_cita_valida(contexto):
    """POST /consultas con cita_id=1 crea la consulta en estado EN_CURSO."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    r = client.post("/consultas", json={"cita_id": ids["cita_id"], "motivo": CITA_MOTIVO}, headers=headers)

    assert r.status_code == 201, r.text
    data = r.json()["data"][0]
    assert data["cita_id"]       == ids["cita_id"]
    assert data["paciente_id"]   == ids["paciente_id"]
    assert data["colaborador_id"] == ids["medico_id"]
    assert data["estado"]        == "EN_CURSO"
    assert data["motivo"]        == CITA_MOTIVO
    assert data["fecha_fin"]     is None


def test_crear_consulta_sin_token_devuelve_401_o_403(contexto):
    """POST /consultas sin Authorization debe rechazarse."""
    client, ids = contexto["client"], contexto["ids"]

    r = client.post("/consultas", json={"cita_id": ids["cita_id"]})

    assert r.status_code in (401, 403)


def test_crear_consulta_cita_inexistente_devuelve_404(contexto):
    """POST /consultas con cita_id=9999 que no existe devuelve 404."""
    client, headers = contexto["client"], contexto["headers"]

    r = client.post("/consultas", json={"cita_id": 9999}, headers=headers)

    assert r.status_code == 404


def test_no_se_puede_crear_dos_consultas_para_la_misma_cita(contexto):
    """La segunda consulta sobre la misma cita devuelve 409."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers)
    r = client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers)

    assert r.status_code == 409


def test_listar_consultas_devuelve_la_consulta_creada(contexto):
    """GET /consultas devuelve la lista con la consulta recién creada."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers)
    r = client.get("/consultas", headers=headers)

    assert r.status_code == 200
    assert len(r.json()["data"]) == 1


def test_ver_consulta_por_id_devuelve_datos_correctos(contexto):
    """GET /consultas/{id} devuelve los datos de la consulta."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    creada = client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers).json()["data"][0]
    r = client.get(f"/consultas/{creada['id']}", headers=headers)

    assert r.status_code == 200
    assert r.json()["data"][0]["id"] == creada["id"]


def test_ver_consulta_inexistente_devuelve_404(contexto):
    """GET /consultas/9999 devuelve 404."""
    client, headers = contexto["client"], contexto["headers"]

    r = client.get("/consultas/9999", headers=headers)

    assert r.status_code == 404


def test_actualizar_anamnesis_y_diagnostico_en_consulta_en_curso(contexto):
    """PATCH /consultas/{id} actualiza anamnesis y diagnóstico mientras está EN_CURSO."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    consulta = client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers).json()["data"][0]
    r = client.patch(
        f"/consultas/{consulta['id']}",
        json={"anamnesis": CONSULTA_ANAMNESIS, "diagnostico": CONSULTA_DIAGNOSTICO},
        headers=headers,
    )

    assert r.status_code == 200
    data = r.json()["data"][0]
    assert data["anamnesis"]   == CONSULTA_ANAMNESIS
    assert data["diagnostico"] == CONSULTA_DIAGNOSTICO
    assert data["estado"]      == "EN_CURSO"


def test_finalizar_consulta_cambia_estado_y_registra_fecha_fin(contexto):
    """PATCH /consultas/{id}/finalizar pasa el estado a FINALIZADA y registra fecha_fin."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    consulta = client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers).json()["data"][0]
    r = client.patch(
        f"/consultas/{consulta['id']}/finalizar",
        json={"diagnostico": CONSULTA_DIAGNOSTICO, "tratamiento": CONSULTA_TRATAMIENTO},
        headers=headers,
    )

    assert r.status_code == 200
    data = r.json()["data"][0]
    assert data["estado"]      == "FINALIZADA"
    assert data["fecha_fin"]   is not None
    assert data["diagnostico"] == CONSULTA_DIAGNOSTICO
    assert data["tratamiento"] == CONSULTA_TRATAMIENTO


def test_no_se_puede_modificar_consulta_finalizada(contexto):
    """PATCH /consultas/{id} sobre consulta FINALIZADA devuelve 409."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    consulta = client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers).json()["data"][0]
    client.patch(f"/consultas/{consulta['id']}/finalizar", json={}, headers=headers)

    r = client.patch(
        f"/consultas/{consulta['id']}",
        json={"anamnesis": "Intento de modificación no permitido"},
        headers=headers,
    )

    assert r.status_code == 409


def test_no_se_puede_finalizar_una_consulta_ya_finalizada(contexto):
    """PATCH /consultas/{id}/finalizar dos veces devuelve 409."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    consulta = client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers).json()["data"][0]
    client.patch(f"/consultas/{consulta['id']}/finalizar", json={}, headers=headers)
    r = client.patch(f"/consultas/{consulta['id']}/finalizar", json={}, headers=headers)

    assert r.status_code == 409


def test_historia_clinica_devuelve_consultas_del_paciente(contexto):
    """GET /pacientes/{id}/historia-clinica devuelve las consultas del paciente."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers)
    r = client.get(f"/pacientes/{ids['paciente_id']}/historia-clinica", headers=headers)

    assert r.status_code == 200
    data = r.json()["data"][0]
    assert data["paciente_id"]    == ids["paciente_id"]
    assert len(data["consultas"]) == 1


def test_historia_clinica_paciente_inexistente_devuelve_404(contexto):
    """GET /pacientes/9999/historia-clinica devuelve 404."""
    client, headers = contexto["client"], contexto["headers"]

    r = client.get("/pacientes/9999/historia-clinica", headers=headers)

    assert r.status_code == 404


# ================================================================
# BLOQUE 2 — PRESCRIPCIONES
# ================================================================

def test_agregar_prescripcion_a_consulta_en_curso(contexto):
    """POST /consultas/{id}/prescripciones agrega Omeprazol a la consulta."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    consulta = client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers).json()["data"][0]
    r = client.post(
        f"/consultas/{consulta['id']}/prescripciones",
        json={
            "medicamento":   PRESCRIPCION_MEDICAMENTO,
            "dosis":         PRESCRIPCION_DOSIS,
            "duracion":      PRESCRIPCION_DURACION,
            "instrucciones": PRESCRIPCION_INSTRUCCIONES,
        },
        headers=headers,
    )

    assert r.status_code == 201
    data = r.json()["data"][0]
    assert data["medicamento"]   == PRESCRIPCION_MEDICAMENTO
    assert data["dosis"]         == PRESCRIPCION_DOSIS
    assert data["duracion"]      == PRESCRIPCION_DURACION
    assert data["consulta_id"]   == consulta["id"]


def test_no_agregar_prescripcion_en_consulta_finalizada(contexto):
    """POST /consultas/{id}/prescripciones sobre consulta FINALIZADA devuelve 409."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    consulta = client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers).json()["data"][0]
    client.patch(f"/consultas/{consulta['id']}/finalizar", json={}, headers=headers)

    r = client.post(
        f"/consultas/{consulta['id']}/prescripciones",
        json={"medicamento": "Paracetamol"},
        headers=headers,
    )

    assert r.status_code == 409


def test_prescripcion_con_medicamento_vacio_devuelve_422(contexto):
    """POST /consultas/{id}/prescripciones con medicamento vacío devuelve 422."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    consulta = client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers).json()["data"][0]
    r = client.post(
        f"/consultas/{consulta['id']}/prescripciones",
        json={"medicamento": ""},
        headers=headers,
    )

    assert r.status_code == 422


# ================================================================
# BLOQUE 3 — ÓRDENES DE EXAMEN
# ================================================================

def test_agregar_orden_examen_a_consulta_en_curso(contexto):
    """POST /consultas/{id}/ordenes-examen agrega ecografía abdominal."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    consulta = client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers).json()["data"][0]
    r = client.post(
        f"/consultas/{consulta['id']}/ordenes-examen",
        json={"tipo_examen": ORDEN_TIPO_EXAMEN, "descripcion": ORDEN_DESCRIPCION},
        headers=headers,
    )

    assert r.status_code == 201
    data = r.json()["data"][0]
    assert data["tipo_examen"]  == ORDEN_TIPO_EXAMEN
    assert data["descripcion"]  == ORDEN_DESCRIPCION
    assert data["consulta_id"]  == consulta["id"]


def test_no_agregar_orden_en_consulta_finalizada(contexto):
    """POST /consultas/{id}/ordenes-examen sobre consulta FINALIZADA devuelve 409."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    consulta = client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers).json()["data"][0]
    client.patch(f"/consultas/{consulta['id']}/finalizar", json={}, headers=headers)

    r = client.post(
        f"/consultas/{consulta['id']}/ordenes-examen",
        json={"tipo_examen": "Radiografía de tórax"},
        headers=headers,
    )

    assert r.status_code == 409


# ================================================================
# BLOQUE 4 — CERTIFICADOS
# ================================================================

def test_generar_certificado_en_consulta_finalizada_produce_pdf(contexto):
    """POST /consultas/{id}/certificados genera un PDF real en base64."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    consulta = client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers).json()["data"][0]
    client.patch(
        f"/consultas/{consulta['id']}/finalizar",
        json={"diagnostico": CONSULTA_DIAGNOSTICO, "tratamiento": CONSULTA_TRATAMIENTO},
        headers=headers,
    )
    r = client.post(
        f"/consultas/{consulta['id']}/certificados",
        json={"tipo": CERTIFICADO_TIPO, "descripcion": CERTIFICADO_DESCRIPCION},
        headers=headers,
    )

    assert r.status_code == 201, r.text
    data = r.json()["data"][0]
    assert data["tipo"]        == CERTIFICADO_TIPO
    assert data["descripcion"] == CERTIFICADO_DESCRIPCION
    assert data["consulta_id"] == consulta["id"]
    assert data["contenido_pdf"] is not None
    # Verificar que el contenido es un PDF real
    pdf_bytes = base64.b64decode(data["contenido_pdf"])
    assert pdf_bytes.startswith(b"%PDF"), "El contenido no es un PDF válido"


def test_no_generar_certificado_en_consulta_en_curso(contexto):
    """POST /consultas/{id}/certificados sobre consulta EN_CURSO devuelve 409."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    consulta = client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers).json()["data"][0]
    r = client.post(
        f"/consultas/{consulta['id']}/certificados",
        json={"tipo": CERTIFICADO_TIPO},
        headers=headers,
    )

    assert r.status_code == 409


def test_no_generar_certificado_consulta_inexistente(contexto):
    """POST /consultas/9999/certificados devuelve 404."""
    client, headers = contexto["client"], contexto["headers"]

    r = client.post(
        "/consultas/9999/certificados",
        json={"tipo": CERTIFICADO_TIPO},
        headers=headers,
    )

    assert r.status_code == 404


def test_ver_certificado_devuelve_datos_correctos(contexto):
    """GET /certificados/{id} devuelve el certificado con tipo correcto."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    consulta = client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers).json()["data"][0]
    client.patch(f"/consultas/{consulta['id']}/finalizar", json={}, headers=headers)
    certificado = client.post(
        f"/consultas/{consulta['id']}/certificados",
        json={"tipo": CERTIFICADO_TIPO, "descripcion": CERTIFICADO_DESCRIPCION},
        headers=headers,
    ).json()["data"][0]

    r = client.get(f"/certificados/{certificado['id']}", headers=headers)

    assert r.status_code == 200
    data = r.json()["data"][0]
    assert data["id"]          == certificado["id"]
    assert data["tipo"]        == CERTIFICADO_TIPO
    assert data["descripcion"] == CERTIFICADO_DESCRIPCION


def test_ver_certificado_inexistente_devuelve_404(contexto):
    """GET /certificados/9999 devuelve 404."""
    client, headers = contexto["client"], contexto["headers"]

    r = client.get("/certificados/9999", headers=headers)

    assert r.status_code == 404


def test_certificado_tipo_vacio_devuelve_422(contexto):
    """POST /consultas/{id}/certificados con tipo vacío devuelve 422."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    consulta = client.post("/consultas", json={"cita_id": ids["cita_id"]}, headers=headers).json()["data"][0]
    client.patch(f"/consultas/{consulta['id']}/finalizar", json={}, headers=headers)

    r = client.post(
        f"/consultas/{consulta['id']}/certificados",
        json={"tipo": ""},
        headers=headers,
    )

    assert r.status_code == 422


def test_certificado_sin_token_devuelve_401_o_403(contexto):
    """POST /consultas/{id}/certificados sin Authorization debe rechazarse."""
    client, ids = contexto["client"], contexto["ids"]

    r = client.post(
        f"/consultas/{ids['cita_id']}/certificados",
        json={"tipo": CERTIFICADO_TIPO},
    )

    assert r.status_code in (401, 403)

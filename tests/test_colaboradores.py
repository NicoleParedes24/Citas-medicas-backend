import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("SECRET_KEY", "test-secret-key-colaboradores-32-bytes-minimum")

from app.core.database import Base, get_db  # noqa: E402
from app.core.security import create_access_token  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def contexto():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    token = create_access_token("1", {"username": "jose_test", "permisos": []})
    headers = {"Authorization": f"Bearer {token}"}
    yield {"client": TestClient(app), "headers": headers, "session_factory": TestingSession}
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_especialidades_crear_listar_y_conflicto(contexto):
    client, headers = contexto["client"], contexto["headers"]
    assert client.get("/especialidades").status_code in (401, 403)

    r = client.post("/especialidades", json={"nombre": "Cardiología", "descripcion": "Corazón"}, headers=headers)
    assert r.status_code == 201, r.text
    especialidad = r.json()["data"][0]
    assert especialidad["nombre"] == "Cardiología"

    assert client.post("/especialidades", json={"nombre": "Cardiología"}, headers=headers).status_code == 409

    listado = client.get("/especialidades", headers=headers)
    assert listado.status_code == 200
    assert len(listado.json()["data"]) == 1


def test_colaboradores_cedula_unica_filtros_y_actualizacion(contexto):
    client, headers = contexto["client"], contexto["headers"]
    especialidad = client.post("/especialidades", json={"nombre": "Pediatría"}, headers=headers).json()["data"][0]

    payload = {
        "cedula": "0123456789",
        "nombres": "Ana",
        "apellidos": "Pérez",
        "tipo": "medico",
        "especialidad_id": especialidad["id"],
        "email": "ana@example.com",
    }
    r = client.post("/colaboradores", json=payload, headers=headers)
    assert r.status_code == 201, r.text
    medico = r.json()["data"][0]
    assert medico["tipo"] == "MEDICO"
    assert medico["especialidad"]["nombre"] == "Pediatría"
    assert medico["horarios"] == []

    # Cédula repetida y formato inválido
    assert client.post("/colaboradores", json=payload, headers=headers).status_code == 409
    assert client.post("/colaboradores", json={**payload, "cedula": "123"}, headers=headers).status_code == 422

    # Especialidad inexistente
    assert client.post("/colaboradores", json={**payload, "cedula": "0987654321", "especialidad_id": 999}, headers=headers).status_code == 404

    # Otro colaborador no médico
    otro = {
        "cedula": "1111111111",
        "nombres": "Luis",
        "apellidos": "Gómez",
        "tipo": "ENFERMERO",
    }
    assert client.post("/colaboradores", json=otro, headers=headers).status_code == 201

    filtrados_medicos = client.get("/colaboradores?tipo=MEDICO", headers=headers).json()["data"]
    assert len(filtrados_medicos) == 1
    assert filtrados_medicos[0]["cedula"] == "0123456789"

    filtrados_esp = client.get(f"/colaboradores?especialidad_id={especialidad['id']}", headers=headers).json()["data"]
    assert len(filtrados_esp) == 1

    ver = client.get(f"/colaboradores/{medico['id']}", headers=headers)
    assert ver.status_code == 200
    assert ver.json()["data"][0]["nombres"] == "Ana"

    actualizado = client.put(
        f"/colaboradores/{medico['id']}",
        json={"telefono": "0999999999", "activo": False},
        headers=headers,
    )
    assert actualizado.status_code == 200, actualizado.text
    data = actualizado.json()["data"][0]
    assert data["telefono"] == "0999999999"
    assert data["activo"] is False

    assert client.get("/colaboradores/999", headers=headers).status_code == 404


def test_horarios_sin_cruce_y_eliminacion(contexto):
    client, headers = contexto["client"], contexto["headers"]
    medico = client.post(
        "/colaboradores",
        json={"cedula": "2222222222", "nombres": "Mario", "apellidos": "Ruiz", "tipo": "MEDICO"},
        headers=headers,
    ).json()["data"][0]
    base = f"/colaboradores/{medico['id']}/horarios"

    # Horario con día con tilde se normaliza
    r = client.post(base, json={"dia_semana": "miércoles", "hora_inicio": "08:00", "hora_fin": "12:00"}, headers=headers)
    assert r.status_code == 201, r.text
    horario = r.json()["data"][0]
    assert horario["dia_semana"] == "MIERCOLES"

    # Se cruza (empieza antes de que termine el existente)
    assert client.post(base, json={"dia_semana": "MIERCOLES", "hora_inicio": "11:00", "hora_fin": "13:00"}, headers=headers).status_code == 409
    # Contiene al existente
    assert client.post(base, json={"dia_semana": "MIERCOLES", "hora_inicio": "07:00", "hora_fin": "13:00"}, headers=headers).status_code == 409
    # Igual horario
    assert client.post(base, json={"dia_semana": "MIERCOLES", "hora_inicio": "08:00", "hora_fin": "12:00"}, headers=headers).status_code == 409
    # Adyacente no se cruza
    assert client.post(base, json={"dia_semana": "MIERCOLES", "hora_inicio": "12:00", "hora_fin": "14:00"}, headers=headers).status_code == 201
    # Otro día no se cruza
    assert client.post(base, json={"dia_semana": "JUEVES", "hora_inicio": "08:00", "hora_fin": "12:00"}, headers=headers).status_code == 201

    # Hora inválida y día inválido
    assert client.post(base, json={"dia_semana": "MARTES", "hora_inicio": "15:00", "hora_fin": "14:00"}, headers=headers).status_code == 422
    assert client.post(base, json={"dia_semana": "MARTES", "hora_inicio": "08:00", "hora_fin": "09:00"}, headers=headers).status_code == 201
    assert client.post(base, json={"dia_semana": "FUNDAY", "hora_inicio": "08:00", "hora_fin": "09:00"}, headers=headers).status_code == 422

    # Colaborador inexistente
    assert client.post("/colaboradores/999/horarios", json={"dia_semana": "LUNES", "hora_inicio": "08:00", "hora_fin": "09:00"}, headers=headers).status_code == 404
    assert client.get("/colaboradores/999/horarios", headers=headers).status_code == 404

    listado = client.get(base, headers=headers)
    assert listado.status_code == 200
    assert len(listado.json()["data"]) == 4

    # Eliminar y verificar que el hueco liberado ya se puede usar
    assert client.delete(f"/horarios/{horario['id']}", headers=headers).status_code == 200
    assert client.delete(f"/horarios/{horario['id']}", headers=headers).status_code == 404
    # 11:00-13:00 sigue cruzándose con el horario adyacente 12:00-14:00
    assert client.post(base, json={"dia_semana": "MIERCOLES", "hora_inicio": "11:00", "hora_fin": "13:00"}, headers=headers).status_code == 409
    # 10:00-12:00 ya no se cruza con nada tras eliminar 08:00-12:00
    assert client.post(base, json={"dia_semana": "MIERCOLES", "hora_inicio": "10:00", "hora_fin": "12:00"}, headers=headers).status_code == 201

    detalle = client.get(f"/colaboradores/{medico['id']}", headers=headers).json()["data"][0]
    assert len(detalle["horarios"]) == 4

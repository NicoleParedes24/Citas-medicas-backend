import os
from datetime import date, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Garantizar variables mínimas antes de importar app.core.config (sin tocar Neon).
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("SECRET_KEY", "test-secret-key-finanzas-32-bytes-minimum")
os.environ.setdefault("IVA_RATE", "0.15")

from app.core.database import Base, get_db  # noqa: E402
from app.core.security import create_access_token  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.configuracion.models import Perfil, PlanCuenta, Usuario  # noqa: E402
from app.modules.finanzas.models import (  # noqa: E402
    AsientoContable,
    Caja,
    Comprobante,
    DetalleComprobante,
    MovimientoCaja,
    Partida,
)
from app.modules.finanzas.repository import FinanzasRepository  # noqa: E402
from app.modules.pacientes.models import DatosFacturacionTercero, Paciente  # noqa: E402


@pytest.fixture()
def contexto():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    # Datos base mínimos: usuario, plan de cuentas (1.1, 2.1, 4.1, 5.1, y una no imputable) y pacientes.
    with TestingSession() as db:
        perfil = Perfil(nombre="CONTADOR", descripcion="Perfil contador")
        usuario = Usuario(
            username="sebas_test",
            email="sebas@test.local",
            password_hash="hash-dummy",
            activo=True,
            perfil=perfil,
        )
        cuentas = [
            PlanCuenta(codigo="1.1", nombre="Caja", tipo="ACTIVO", es_imputable=True),
            PlanCuenta(codigo="2.1", nombre="IVA por pagar", tipo="PASIVO", es_imputable=True),
            PlanCuenta(codigo="4.1", nombre="Ingresos por servicios", tipo="INGRESO", es_imputable=True),
            PlanCuenta(codigo="5.1", nombre="Gastos operativos", tipo="GASTO", es_imputable=True),
            PlanCuenta(codigo="5", nombre="Gastos (grupo)", tipo="GASTO", es_imputable=False),
        ]
        tercero = DatosFacturacionTercero(ruc="0102030405001", razon_social="Empresa Demo S.A.")
        paciente_con_tercero = Paciente(
            cedula="0102030405",
            nombres="Carlos",
            apellidos="Mendoza",
            datos_facturacion_tercero=tercero,
        )
        paciente_sin_tercero = Paciente(
            cedula="0908070605",
            nombres="Lucía",
            apellidos="Gómez",
        )
        db.add_all([perfil, usuario, *cuentas, paciente_con_tercero, paciente_sin_tercero])
        db.commit()
        ids = {
            "usuario_id": usuario.id,
            "paciente_tercero_id": paciente_con_tercero.id,
            "paciente_simple_id": paciente_sin_tercero.id,
            "cuenta_gasto_id": cuentas[3].id,
            "cuenta_no_imputable_id": cuentas[4].id,
        }

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    token = create_access_token(str(ids["usuario_id"]), {"username": "sebas_test", "permisos": []})
    headers = {"Authorization": f"Bearer {token}"}

    client = TestClient(app)
    yield {"client": client, "headers": headers, "session_factory": TestingSession, "ids": ids}

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_ciclo_vida_caja_y_conflictos(contexto):
    client, headers = contexto["client"], contexto["headers"]

    # Abrir caja
    r = client.post("/cajas/abrir", json={"saldo_inicial": "100.00", "observaciones": "Turno mañana"}, headers=headers)
    assert r.status_code == 201, r.text
    caja = r.json()["data"][0]
    assert caja["estado"] == "ABIERTA"
    assert Decimal(caja["saldo_actual"]) == Decimal("100.00")

    # No permite abrir una segunda caja mientras hay una abierta
    r_dup = client.post("/cajas/abrir", json={"saldo_inicial": "50.00"}, headers=headers)
    assert r_dup.status_code == 409

    # Ver saldo actual
    r_ver = client.get(f"/cajas/{caja['id']}", headers=headers)
    assert r_ver.status_code == 200
    assert Decimal(r_ver.json()["data"][0]["saldo_actual"]) == Decimal("100.00")

    # Cerrar caja
    r_cerrar = client.post(f"/cajas/{caja['id']}/cerrar", json={"observaciones": "Sin novedades"}, headers=headers)
    assert r_cerrar.status_code == 200
    cerrada = r_cerrar.json()["data"][0]
    assert cerrada["estado"] == "CERRADA"
    assert Decimal(cerrada["saldo_cierre"]) == Decimal("100.00")

    # No permite cerrar dos veces
    r_cerrar2 = client.post(f"/cajas/{caja['id']}/cerrar", headers=headers)
    assert r_cerrar2.status_code == 409

    # Caja inexistente -> 404
    assert client.get("/cajas/9999", headers=headers).status_code == 404


def test_emitir_comprobante_actualiza_caja_y_cuadra_contabilidad(contexto):
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    # Sin caja abierta -> 409
    payload = {
        "paciente_id": ids["paciente_tercero_id"],
        "tipo": "FACTURA",
        "forma_pago": "EFECTIVO",
        "usar_datos_tercero": True,
        "detalles": [
            {"descripcion": "Consulta médica general", "cantidad": 1, "precio_unitario": "40.00", "grava_iva": True},
            {"descripcion": "Curación básica", "cantidad": 2, "precio_unitario": "10.00", "grava_iva": False},
        ],
    }
    assert client.post("/comprobantes", json=payload, headers=headers).status_code == 409

    # Abrir caja con 50.00
    caja = client.post("/cajas/abrir", json={"saldo_inicial": "50.00"}, headers=headers).json()["data"][0]

    # Emitir comprobante: subtotal = 40 + 20 = 60.00, iva = 15% de 40 = 6.00, total = 66.00
    r = client.post("/comprobantes", json=payload, headers=headers)
    assert r.status_code == 201, r.text
    comp = r.json()["data"][0]
    assert Decimal(comp["subtotal"]) == Decimal("60.00")
    assert Decimal(comp["iva"]) == Decimal("6.00")
    assert Decimal(comp["total"]) == Decimal("66.00")
    assert comp["datos_facturacion_tercero_id"] is not None
    assert len(comp["detalles"]) == 2

    # Asiento cuadrado: Debe == Haber == 66.00 (3 partidas: Caja 66, Ingresos 60, IVA 6)
    asiento = comp["asiento"]
    assert Decimal(asiento["total_debe"]) == Decimal("66.00")
    assert Decimal(asiento["total_haber"]) == Decimal("66.00")
    assert len(asiento["partidas"]) == 3

    # Saldo de caja actualizado: 50 + 66 = 116.00
    r_caja = client.get(f"/cajas/{caja['id']}", headers=headers).json()["data"][0]
    assert Decimal(r_caja["saldo_actual"]) == Decimal("116.00")

    # Diario de movimientos registra el INGRESO
    movs = client.get(f"/cajas/{caja['id']}/movimientos", headers=headers).json()["data"]
    assert len(movs) == 1
    assert movs[0]["tipo"] == "INGRESO"
    assert Decimal(movs[0]["monto"]) == Decimal("66.00")

    # Consultar comprobante por ID y listado por fechas
    assert client.get(f"/comprobantes/{comp['id']}", headers=headers).status_code == 200
    hoy = date.today().isoformat()
    manana = (date.today() + timedelta(days=1)).isoformat()
    ayer = (date.today() - timedelta(days=1)).isoformat()
    assert len(client.get(f"/comprobantes?desde={hoy}&hasta={manana}", headers=headers).json()["data"]) == 1
    assert client.get(f"/comprobantes?desde={manana}&hasta={ayer}", headers=headers).status_code == 422


def test_atomicidad_cobro_rollback_total_si_falla_asiento(contexto, monkeypatch):
    """Decisión D1: si falla el asiento contable, NO debe guardarse comprobante ni movimiento ni cambiar saldo."""
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]
    session_factory = contexto["session_factory"]

    caja = client.post("/cajas/abrir", json={"saldo_inicial": "200.00"}, headers=headers).json()["data"][0]

    def simular_fallo_asiento(self, asiento):
        raise RuntimeError("Fallo simulado al registrar asiento contable")

    monkeypatch.setattr(FinanzasRepository, "agregar_asiento", simular_fallo_asiento)

    payload = {
        "paciente_id": ids["paciente_simple_id"],
        "detalles": [{"descripcion": "Consulta", "cantidad": 1, "precio_unitario": "30.00", "grava_iva": True}],
    }
    with pytest.raises(RuntimeError, match="Fallo simulado"):
        client.post("/comprobantes", json=payload, headers=headers)

    with session_factory() as db:
        assert db.scalars(select(Comprobante)).all() == []
        assert db.scalars(select(DetalleComprobante)).all() == []
        assert db.scalars(select(MovimientoCaja)).all() == []
        assert db.scalars(select(AsientoContable)).all() == []
        assert db.scalars(select(Partida)).all() == []
        caja_db = db.get(Caja, caja["id"])
        assert Decimal(caja_db.saldo_actual) == Decimal("200.00")


def test_registrar_egreso_y_validaciones(contexto):
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    # Sin caja abierta -> 409
    assert client.post("/egresos", json={"concepto": "Insumos", "monto": "10.00"}, headers=headers).status_code == 409

    caja = client.post("/cajas/abrir", json={"saldo_inicial": "80.00"}, headers=headers).json()["data"][0]

    # Saldo insuficiente -> 422
    r_insuf = client.post("/egresos", json={"concepto": "Equipo caro", "monto": "90.00"}, headers=headers)
    assert r_insuf.status_code == 422

    # Cuenta no imputable -> 422
    r_no_imp = client.post(
        "/egresos",
        json={"concepto": "Papelería", "monto": "15.00", "cuenta_gasto_id": ids["cuenta_no_imputable_id"]},
        headers=headers,
    )
    assert r_no_imp.status_code == 422

    # Egreso válido (usa cuenta 5.1 por defecto)
    r_ok = client.post("/egresos", json={"concepto": "Compra de alcohol y gasas", "monto": "25.50"}, headers=headers)
    assert r_ok.status_code == 201, r_ok.text
    egreso = r_ok.json()["data"][0]
    assert Decimal(egreso["saldo_caja_actual"]) == Decimal("54.50")
    assert egreso["movimiento"]["tipo"] == "EGRESO"
    assert Decimal(egreso["asiento"]["total_debe"]) == Decimal("25.50")
    assert Decimal(egreso["asiento"]["total_haber"]) == Decimal("25.50")


def test_reglas_tercero_y_autenticacion(contexto):
    client, headers, ids = contexto["client"], contexto["headers"], contexto["ids"]

    # Sin token -> 401/403
    assert client.post("/cajas/abrir", json={"saldo_inicial": "10.00"}).status_code in (401, 403)

    client.post("/cajas/abrir", json={"saldo_inicial": "10.00"}, headers=headers)

    # Paciente sin datos de tercero pidiendo usar_datos_tercero=True -> 422
    r = client.post(
        "/comprobantes",
        json={
            "paciente_id": ids["paciente_simple_id"],
            "usar_datos_tercero": True,
            "detalles": [{"descripcion": "Consulta", "cantidad": 1, "precio_unitario": "20.00"}],
        },
        headers=headers,
    )
    assert r.status_code == 422

    # Validación Pydantic: saldo negativo y detalles vacíos -> 422
    assert client.post("/cajas/abrir", json={"saldo_inicial": "-5.00"}, headers=headers).status_code == 422
    assert client.post("/comprobantes", json={"paciente_id": ids["paciente_simple_id"], "detalles": []}, headers=headers).status_code == 422

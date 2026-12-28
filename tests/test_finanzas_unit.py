"""4 pruebas unitarias puras (sin BD ni HTTP) del módulo de Finanzas (REQ-08)."""

from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.core.exceptions import ReglaNegocioError
from app.modules.configuracion.models import PlanCuenta
from app.modules.finanzas.models import Partida
from app.modules.finanzas.schemas import CajaAbrirRequest, ComprobanteCreate, EgresoCreate
from app.modules.finanzas.service import FinanzasService, _redondear


def test_1_redondeo_monetario_decimal():
    """Verifica el redondeo financiero a 2 decimales con ROUND_HALF_UP."""
    assert _redondear(Decimal("10.005")) == Decimal("10.01")
    assert _redondear(Decimal("19.994")) == Decimal("19.99")
    assert _redondear(Decimal("40.00") * Decimal("0.15")) == Decimal("6.00")


def test_2_validar_partida_doble_debe_igual_haber():
    """Verifica que el asiento solo sea válido cuando sum(Debe) == sum(Haber) > 0."""
    partidas_cuadradas = [
        Partida(plan_cuenta_id=1, debe=Decimal("66.00"), haber=Decimal("0.00")),
        Partida(plan_cuenta_id=2, debe=Decimal("0.00"), haber=Decimal("60.00")),
        Partida(plan_cuenta_id=3, debe=Decimal("0.00"), haber=Decimal("6.00")),
    ]
    debe, haber = FinanzasService._validar_partida_doble(partidas_cuadradas)
    assert debe == Decimal("66.00")
    assert haber == Decimal("66.00")

    partidas_descuadradas = [
        Partida(plan_cuenta_id=1, debe=Decimal("66.00"), haber=Decimal("0.00")),
        Partida(plan_cuenta_id=2, debe=Decimal("0.00"), haber=Decimal("50.00")),
    ]
    with pytest.raises(ReglaNegocioError):
        FinanzasService._validar_partida_doble(partidas_descuadradas)

    with pytest.raises(ReglaNegocioError):
        FinanzasService._validar_partida_doble([])


def test_3_exigir_cuenta_contable_imputable():
    """Verifica que solo se permitan cuentas existentes y marcadas como imputables."""
    cuenta_ok = PlanCuenta(codigo="1.1", nombre="Caja", tipo="ACTIVO", es_imputable=True)
    assert FinanzasService._exigir_cuenta_imputable(cuenta_ok, "1.1 Caja") is cuenta_ok

    cuenta_grupo = PlanCuenta(codigo="5", nombre="Gastos", tipo="GASTO", es_imputable=False)
    with pytest.raises(ReglaNegocioError):
        FinanzasService._exigir_cuenta_imputable(cuenta_grupo, "5 Gastos")

    with pytest.raises(ReglaNegocioError):
        FinanzasService._exigir_cuenta_imputable(None, "5.1 Gastos operativos")


def test_4_validacion_schemas_finanzas():
    """Verifica reglas de entrada en CajaAbrirRequest, ComprobanteCreate y EgresoCreate."""
    caja = CajaAbrirRequest(saldo_inicial=Decimal("100.00"))
    assert caja.saldo_inicial == Decimal("100.00")

    with pytest.raises(ValidationError):
        CajaAbrirRequest(saldo_inicial=Decimal("-1.00"))

    with pytest.raises(ValidationError):
        ComprobanteCreate(paciente_id=1, detalles=[])

    with pytest.raises(ValidationError):
        EgresoCreate(concepto="Insumos", monto=Decimal("0.00"))

    egreso = EgresoCreate(concepto="Compra de gasas", monto=Decimal("12.50"))
    assert egreso.monto == Decimal("12.50")

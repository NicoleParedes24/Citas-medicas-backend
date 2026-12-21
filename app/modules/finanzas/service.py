from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import ConflictoError, NoEncontradoError, ReglaNegocioError
from app.modules.configuracion.models import PlanCuenta
from app.modules.configuracion.service import ConfiguracionService
from app.modules.finanzas.models import (
    ZONA_ECUADOR,
    AsientoContable,
    Caja,
    Comprobante,
    DetalleComprobante,
    MovimientoCaja,
    Partida,
)
from app.modules.finanzas.repository import FinanzasRepository
from app.modules.finanzas.schemas import (
    AsientoContableResponse,
    CajaAbrirRequest,
    CajaCerrarRequest,
    CajaResponse,
    ComprobanteCreate,
    ComprobanteDetalleResponse,
    ComprobanteResumenResponse,
    EgresoCreate,
    EgresoResponse,
    MovimientoCajaResponse,
)
from app.modules.pacientes.service import PacientesService

CODIGO_CUENTA_CAJA = "1.1"
CODIGO_CUENTA_INGRESOS = "4.1"
CODIGO_CUENTA_IVA = "2.1"
CODIGO_CUENTA_GASTO_DEFAULT = "5.1"

CERO = Decimal("0.00")


def _redondear(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class FinanzasService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = FinanzasRepository(db)
        self.pacientes_service = PacientesService(db)
        self.config_service = ConfiguracionService(db)

    # ---- Helpers internos ----
    def _obtener_mapa_cuentas(self) -> tuple[dict[str, PlanCuenta], dict[int, PlanCuenta]]:
        cuentas = self.config_service.listar_plan_cuentas()
        por_codigo = {c.codigo: c for c in cuentas}
        por_id = {c.id: c for c in cuentas}
        return por_codigo, por_id

    @staticmethod
    def _exigir_cuenta_imputable(cuenta: PlanCuenta | None, etiqueta: str) -> PlanCuenta:
        if cuenta is None:
            raise ReglaNegocioError(f"No existe la cuenta contable requerida: {etiqueta}")
        if not cuenta.es_imputable:
            raise ReglaNegocioError(
                f"La cuenta contable '{cuenta.codigo} - {cuenta.nombre}' no es imputable"
            )
        return cuenta

    @staticmethod
    def _validar_partida_doble(partidas: list[Partida]) -> tuple[Decimal, Decimal]:
        total_debe = _redondear(sum((p.debe for p in partidas), CERO))
        total_haber = _redondear(sum((p.haber for p in partidas), CERO))
        if total_debe <= CERO or total_debe != total_haber:
            raise ReglaNegocioError(
                f"Asiento descuadrado: Debe ({total_debe}) != Haber ({total_haber})"
            )
        return total_debe, total_haber

    # ---- Caja ----
    def abrir_caja(self, datos: CajaAbrirRequest, usuario_id: int) -> dict:
        if self.repo.obtener_caja_abierta() is not None:
            raise ConflictoError("Ya existe una caja abierta. Debe cerrarla antes de abrir otra")

        saldo_inicial = _redondear(datos.saldo_inicial)
        caja = Caja(
            usuario_apertura_id=usuario_id,
            saldo_inicial=saldo_inicial,
            saldo_actual=saldo_inicial,
            estado="ABIERTA",
            observaciones=datos.observaciones,
        )
        guardada = self.repo.guardar_caja(caja)
        return CajaResponse.model_validate(guardada).model_dump(mode="json")

    def cerrar_caja(self, caja_id: int, datos: CajaCerrarRequest | None, usuario_id: int) -> dict:
        caja = self.repo.obtener_caja(caja_id)
        if not caja:
            raise NoEncontradoError("Caja no encontrada")
        if caja.estado != "ABIERTA":
            raise ConflictoError("La caja ya se encuentra cerrada")

        caja.estado = "CERRADA"
        caja.fecha_cierre = datetime.now(ZONA_ECUADOR)
        caja.usuario_cierre_id = usuario_id
        caja.saldo_cierre = _redondear(Decimal(caja.saldo_actual))
        if datos and datos.observaciones is not None:
            caja.observaciones = datos.observaciones

        cerrada = self.repo.guardar_caja(caja)
        return CajaResponse.model_validate(cerrada).model_dump(mode="json")

    def ver_caja(self, caja_id: int) -> dict:
        caja = self.repo.obtener_caja(caja_id)
        if not caja:
            raise NoEncontradoError("Caja no encontrada")
        return CajaResponse.model_validate(caja).model_dump(mode="json")

    def listar_movimientos(self, caja_id: int) -> list[dict]:
        if not self.repo.obtener_caja(caja_id):
            raise NoEncontradoError("Caja no encontrada")
        movimientos = self.repo.listar_movimientos_caja(caja_id)
        return [MovimientoCajaResponse.model_validate(m).model_dump(mode="json") for m in movimientos]

    # ---- Comprobantes (Transacción atómica — Decisión D1) ----
    def emitir_comprobante(self, datos: ComprobanteCreate, usuario_id: int) -> dict:
        caja = self.repo.obtener_caja_abierta()
        if not caja:
            raise ConflictoError("No hay una caja abierta para registrar el cobro")

        paciente = self.pacientes_service.ver(datos.paciente_id)
        tercero_id: int | None = None
        if datos.usar_datos_tercero:
            if not paciente.datos_facturacion_tercero_id:
                raise ReglaNegocioError(
                    "El paciente no tiene datos de facturación de tercero registrados",
                    "usar_datos_tercero",
                )
            tercero_id = paciente.datos_facturacion_tercero_id

        tasa_iva = Decimal(str(settings.iva_rate))
        subtotal = CERO
        base_iva = CERO
        detalles_modelos: list[DetalleComprobante] = []

        for item in datos.detalles:
            precio = _redondear(item.precio_unitario)
            subtotal_linea = _redondear(precio * item.cantidad)
            subtotal += subtotal_linea
            if item.grava_iva:
                base_iva += subtotal_linea
            detalles_modelos.append(
                DetalleComprobante(
                    descripcion=item.descripcion.strip(),
                    cantidad=item.cantidad,
                    precio_unitario=precio,
                    grava_iva=item.grava_iva,
                    subtotal_linea=subtotal_linea,
                )
            )

        subtotal = _redondear(subtotal)
        iva = _redondear(base_iva * tasa_iva)
        total = _redondear(subtotal + iva)

        por_codigo, _ = self._obtener_mapa_cuentas()
        cuenta_caja = self._exigir_cuenta_imputable(por_codigo.get(CODIGO_CUENTA_CAJA), f"{CODIGO_CUENTA_CAJA} Caja")
        cuenta_ingresos = self._exigir_cuenta_imputable(
            por_codigo.get(CODIGO_CUENTA_INGRESOS), f"{CODIGO_CUENTA_INGRESOS} Ingresos por servicios"
        )
        cuenta_iva = (
            self._exigir_cuenta_imputable(por_codigo.get(CODIGO_CUENTA_IVA), f"{CODIGO_CUENTA_IVA} IVA por pagar")
            if iva > CERO
            else None
        )

        # Persistencia atómica: comprobante + caja + asiento contable
        try:
            numero_comp = self.repo.siguiente_numero_comprobante()
            comprobante = Comprobante(
                numero=numero_comp,
                tipo=datos.tipo,
                paciente_id=paciente.id,
                datos_facturacion_tercero_id=tercero_id,
                caja_id=caja.id,
                consulta_id=datos.consulta_id,
                forma_pago=datos.forma_pago,
                subtotal=subtotal,
                iva=iva,
                total=total,
                estado="EMITIDO",
                usuario_id=usuario_id,
                detalles=detalles_modelos,
            )
            self.repo.agregar_comprobante(comprobante)

            nuevo_saldo = _redondear(Decimal(caja.saldo_actual) + total)
            caja.saldo_actual = nuevo_saldo
            movimiento = MovimientoCaja(
                caja_id=caja.id,
                tipo="INGRESO",
                concepto=f"Cobro {datos.tipo} {numero_comp} - {paciente.nombres} {paciente.apellidos}",
                monto=total,
                saldo_posterior=nuevo_saldo,
                comprobante_id=comprobante.id,
                usuario_id=usuario_id,
            )
            self.repo.agregar_movimiento(movimiento)

            partidas = [
                Partida(
                    plan_cuenta_id=cuenta_caja.id,
                    descripcion=f"Ingreso a caja por {numero_comp}",
                    debe=total,
                    haber=CERO,
                ),
                Partida(
                    plan_cuenta_id=cuenta_ingresos.id,
                    descripcion=f"Ingresos por servicios médicos {numero_comp}",
                    debe=CERO,
                    haber=subtotal,
                ),
            ]
            if iva > CERO and cuenta_iva is not None:
                partidas.append(
                    Partida(
                        plan_cuenta_id=cuenta_iva.id,
                        descripcion=f"IVA cobrado {numero_comp}",
                        debe=CERO,
                        haber=iva,
                    )
                )

            total_debe, total_haber = self._validar_partida_doble(partidas)
            asiento = AsientoContable(
                numero=self.repo.siguiente_numero_asiento(),
                descripcion=f"Cobro comprobante {numero_comp}",
                comprobante_id=comprobante.id,
                movimiento_caja_id=movimiento.id,
                total_debe=total_debe,
                total_haber=total_haber,
                usuario_id=usuario_id,
                partidas=partidas,
            )
            self.repo.agregar_asiento(asiento)

            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        completo = self.repo.obtener_comprobante(comprobante.id)
        return ComprobanteDetalleResponse.model_validate(completo).model_dump(mode="json")

    def listar_comprobantes(self, desde: date | None = None, hasta: date | None = None) -> list[dict]:
        if desde and hasta and desde > hasta:
            raise ReglaNegocioError("La fecha 'desde' no puede ser mayor que 'hasta'", "desde")
        comprobantes = self.repo.listar_comprobantes(desde, hasta)
        return [ComprobanteResumenResponse.model_validate(c).model_dump(mode="json") for c in comprobantes]

    def ver_comprobante(self, comprobante_id: int) -> dict:
        comprobante = self.repo.obtener_comprobante(comprobante_id)
        if not comprobante:
            raise NoEncontradoError("Comprobante no encontrado")
        return ComprobanteDetalleResponse.model_validate(comprobante).model_dump(mode="json")

    # ---- Egresos (Transacción atómica) ----
    def registrar_egreso(self, datos: EgresoCreate, usuario_id: int) -> dict:
        caja = self.repo.obtener_caja_abierta()
        if not caja:
            raise ConflictoError("No hay una caja abierta para registrar el egreso")

        monto = _redondear(datos.monto)
        saldo_actual = _redondear(Decimal(caja.saldo_actual))
        if monto > saldo_actual:
            raise ReglaNegocioError(
                f"Saldo insuficiente en caja (disponible: {saldo_actual}, requerido: {monto})",
                "monto",
            )

        por_codigo, por_id = self._obtener_mapa_cuentas()
        cuenta_caja = self._exigir_cuenta_imputable(por_codigo.get(CODIGO_CUENTA_CAJA), f"{CODIGO_CUENTA_CAJA} Caja")

        if datos.cuenta_gasto_id is not None:
            cuenta_gasto = por_id.get(datos.cuenta_gasto_id)
            if cuenta_gasto is None:
                raise NoEncontradoError("Cuenta contable de gasto no encontrada")
            cuenta_gasto = self._exigir_cuenta_imputable(cuenta_gasto, str(datos.cuenta_gasto_id))
        else:
            cuenta_gasto = self._exigir_cuenta_imputable(
                por_codigo.get(CODIGO_CUENTA_GASTO_DEFAULT),
                f"{CODIGO_CUENTA_GASTO_DEFAULT} (o indique cuenta_gasto_id)",
            )

        try:
            nuevo_saldo = _redondear(saldo_actual - monto)
            caja.saldo_actual = nuevo_saldo

            movimiento = MovimientoCaja(
                caja_id=caja.id,
                tipo="EGRESO",
                concepto=datos.concepto.strip(),
                monto=monto,
                saldo_posterior=nuevo_saldo,
                usuario_id=usuario_id,
            )
            self.repo.agregar_movimiento(movimiento)

            partidas = [
                Partida(
                    plan_cuenta_id=cuenta_gasto.id,
                    descripcion=datos.concepto.strip(),
                    debe=monto,
                    haber=CERO,
                ),
                Partida(
                    plan_cuenta_id=cuenta_caja.id,
                    descripcion=f"Salida de caja: {datos.concepto.strip()}",
                    debe=CERO,
                    haber=monto,
                ),
            ]
            total_debe, total_haber = self._validar_partida_doble(partidas)

            asiento = AsientoContable(
                numero=self.repo.siguiente_numero_asiento(),
                descripcion=f"Egreso de caja: {datos.concepto.strip()}",
                movimiento_caja_id=movimiento.id,
                total_debe=total_debe,
                total_haber=total_haber,
                usuario_id=usuario_id,
                partidas=partidas,
            )
            self.repo.agregar_asiento(asiento)

            self.db.commit()
            self.db.refresh(movimiento)
            self.db.refresh(asiento)
        except Exception:
            self.db.rollback()
            raise

        respuesta = EgresoResponse(
            movimiento=MovimientoCajaResponse.model_validate(movimiento),
            asiento=AsientoContableResponse.model_validate(asiento),
            saldo_caja_actual=nuevo_saldo,
        )
        return respuesta.model_dump(mode="json")

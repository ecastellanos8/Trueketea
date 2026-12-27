"""Pruebas unitarias del Banco de Tiempo, precisión Decimal e idempotencia (DA-05)."""
from decimal import Decimal
import unittest

from dominio.billetera import Billetera
from dominio.movimiento import TipoMovimiento
from dominio.parametros_comunidad import ParametrosComunidad
from dominio.reserva import EstadoReserva, Reserva
from dominio.transaccion import EstadoTransaccion, Transaccion


class TestBilleteraIdempotencia(unittest.TestCase):
    def test_saldo_inicial_desde_parametros_comunidad(self):
        parametros = ParametrosComunidad()
        saldo_inicial = parametros.getSaldoInicial()
        self.assertEqual(saldo_inicial, Decimal("10.00"))

        billetera = Billetera(idBilletera="BILL-001", idMiembro="USR-001")
        billetera.registrarMovimiento(
            billeteraId="BILL-001",
            monto=saldo_inicial,
            tipo=TipoMovimiento.CREDITO_INICIAL,
            referenciaId="USR-001",
            claveOp="op-alta-001",
        )
        self.assertEqual(billetera.calcularSaldo(), Decimal("10.00"))

    def test_idempotencia_en_registrar_movimiento(self):
        billetera = Billetera(idBilletera="BILL-002", idMiembro="USR-002")
        mov1 = billetera.registrarMovimiento(
            billeteraId="BILL-002",
            monto=Decimal("2.50"),
            tipo=TipoMovimiento.CREDITO,
            referenciaId="TX-042",
            claveOp="op-tx042-cred",
        )
        # Reintento con la misma claveOp no debe duplicar el saldo
        mov2 = billetera.registrarMovimiento(
            billeteraId="BILL-002",
            monto=Decimal("2.50"),
            tipo=TipoMovimiento.CREDITO,
            referenciaId="TX-042",
            claveOp="op-tx042-cred",
        )
        self.assertEqual(mov1.idMovimiento, mov2.idMovimiento)
        self.assertEqual(len(billetera.movimientos), 1)
        self.assertEqual(billetera.calcularSaldo(), Decimal("2.50"))

    def test_liberar_reserva_y_cierre_transaccion(self):
        reserva = Reserva(
            idBilletera="BILL-003",
            monto=Decimal("3.00"),
            claveOp="op-res-1",
            idTransaccion="TX-100",
        )
        self.assertTrue(
            reserva.liberarReserva(reserva.idReserva, "LIQUIDACION_EXITOSA", "op-cierre-1")
        )
        self.assertEqual(reserva.estado, EstadoReserva.APLICADA)

        tx = Transaccion(
            idProveedor="USR-A",
            idReceptor="USR-B",
            idPublicacion="PUB-1",
            montoHoras=Decimal("3.00"),
            estado=EstadoTransaccion.ACORDADA,
        )
        tx.iniciarServicio()
        self.assertEqual(tx.estado, EstadoTransaccion.EN_CURSO)
        self.assertEqual(tx.confirmarEntrega("USR-A"), EstadoTransaccion.CONFIRMADA_PARCIAL)
        self.assertEqual(tx.confirmarEntrega("USR-B"), EstadoTransaccion.COMPLETADA)

    def test_rechaza_cierre_en_estado_pendiente(self):
        tx = Transaccion(
            idProveedor="USR-A",
            idReceptor="USR-B",
            idPublicacion="PUB-1",
            montoHoras=Decimal("1.50"),
            estado=EstadoTransaccion.PENDIENTE,
        )
        with self.assertRaises(ValueError):
            tx.confirmarEntrega("USR-A")


if __name__ == "__main__":
    unittest.main()

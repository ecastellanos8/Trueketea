"""Billetera del Banco de Tiempo basada en movimientos inmutables y precisión Decimal."""
from dataclasses import dataclass, field
from decimal import Decimal
from typing import List

from dominio.movimiento import Movimiento, TipoMovimiento
from dominio.reserva import EstadoReserva, Reserva


@dataclass
class Billetera:
    idBilletera: str
    idMiembro: str
    movimientos: List[Movimiento] = field(default_factory=list)
    reservas: List[Reserva] = field(default_factory=list)

    def calcularSaldo(self) -> Decimal:
        """Deriva el saldo total únicamente a partir de movimientos inmutables."""
        return sum((m.monto for m in self.movimientos), Decimal("0.00"))

    def calcularSaldoDisponible(self) -> Decimal:
        """Descuenta del saldo total las reservas actualmente en estado ACTIVA."""
        reservado = sum(
            (r.monto for r in self.reservas if r.estado == EstadoReserva.ACTIVA),
            Decimal("0.00"),
        )
        return self.calcularSaldo() - reservado

    def registrarMovimiento(
        self,
        billeteraId: str,
        monto: Decimal,
        tipo: TipoMovimiento,
        referenciaId: str,
        claveOp: str,
    ) -> Movimiento:
        """Registra un movimiento inmutable de forma idempotente según claveOp."""
        if billeteraId != self.idBilletera:
            raise ValueError(f"La billetera {billeteraId} no coincide con {self.idBilletera}.")
        if not isinstance(monto, Decimal):
            raise TypeError("El monto debe ser una instancia de decimal.Decimal.")

        # Control de idempotencia por claveOp
        for mov_existente in self.movimientos:
            if mov_existente.claveOp == claveOp:
                return mov_existente

        movimiento = Movimiento(
            billeteraId=billeteraId,
            monto=monto,
            tipo=tipo,
            referenciaId=referenciaId,
            claveOp=claveOp,
        )
        self.movimientos.append(movimiento)
        return movimiento

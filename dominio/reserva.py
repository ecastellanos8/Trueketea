"""Reservas de saldo previas a la ejecución de un servicio."""
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
import uuid


class EstadoReserva(str, Enum):
    ACTIVA = "ACTIVA"
    APLICADA = "APLICADA"
    LIBERADA = "LIBERADA"
    EXPIRADA = "EXPIRADA"


@dataclass
class Reserva:
    idBilletera: str
    monto: Decimal
    claveOp: str
    idTransaccion: str = ""
    estado: EstadoReserva = EstadoReserva.ACTIVA
    motivoCierre: str = ""
    idReserva: str = field(default_factory=lambda: f"RES-{uuid.uuid4().hex[:8].upper()}")

    def crearReserva(self, monto: Decimal, claveOp: str) -> bool:
        """Inicializa una reserva activa validando monto positivo en Decimal."""
        if monto <= Decimal("0"):
            return False
        self.monto = monto
        self.claveOp = claveOp
        self.estado = EstadoReserva.ACTIVA
        return True

    def liberarReserva(self, reservaId: str, motivo: str, claveOp: str) -> bool:
        """Libera o aplica una reserva activa respetando la firma oficial del DAS."""
        if self.idReserva != reservaId or self.estado != EstadoReserva.ACTIVA:
            return False
        self.motivoCierre = motivo
        self.claveOp = claveOp
        if motivo == "LIQUIDACION_EXITOSA":
            self.estado = EstadoReserva.APLICADA
        else:
            self.estado = EstadoReserva.LIBERADA
        return True

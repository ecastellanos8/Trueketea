"""Entidad Transaccion y máquina de estados oficial (EstadoTransaccion)."""
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
import uuid


class EstadoTransaccion(str, Enum):
    PENDIENTE = "PENDIENTE"
    ACORDADA = "ACORDADA"
    EN_CURSO = "EN_CURSO"
    CONFIRMADA_PARCIAL = "CONFIRMADA_PARCIAL"
    COMPLETADA = "COMPLETADA"
    CANCELADA = "CANCELADA"
    EN_DISPUTA = "EN_DISPUTA"


@dataclass
class Transaccion:
    idProveedor: str
    idReceptor: str
    idPublicacion: str
    montoHoras: Decimal
    idReserva: str = ""
    estado: EstadoTransaccion = EstadoTransaccion.PENDIENTE
    confirmacionProveedor: bool = False
    confirmacionReceptor: bool = False
    idTransaccion: str = field(default_factory=lambda: f"TX-{uuid.uuid4().hex[:8].upper()}")

    def iniciarServicio(self) -> None:
        if self.estado != EstadoTransaccion.ACORDADA:
            raise ValueError("Solo se puede iniciar una transacción en estado ACORDADA.")
        self.estado = EstadoTransaccion.EN_CURSO

    def validarEstadoParaCierre(self) -> bool:
        return self.estado in {EstadoTransaccion.EN_CURSO, EstadoTransaccion.CONFIRMADA_PARCIAL}

    def confirmarEntrega(self, idMiembro: str) -> EstadoTransaccion:
        if not self.validarEstadoParaCierre():
            raise ValueError(
                f"Solo se pueden cerrar transacciones en estado EN_CURSO o CONFIRMADA_PARCIAL. "
                f"Estado actual: {self.estado.value}"
            )
        if idMiembro == self.idProveedor:
            self.confirmacionProveedor = True
        elif idMiembro == self.idReceptor:
            self.confirmacionReceptor = True
        else:
            raise PermissionError("El miembro no participa en esta transacción.")

        if self.confirmacionProveedor and self.confirmacionReceptor:
            self.estado = EstadoTransaccion.COMPLETADA
        else:
            self.estado = EstadoTransaccion.CONFIRMADA_PARCIAL
        return self.estado

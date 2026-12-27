"""Movimientos inmutables del Banco de Tiempo (DA-05)."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
import uuid


class TipoMovimiento(str, Enum):
    CREDITO = "CREDITO"
    DEBITO = "DEBITO"
    CREDITO_INICIAL = "CREDITO_INICIAL"


@dataclass(frozen=True)
class Movimiento:
    billeteraId: str
    monto: Decimal
    tipo: TipoMovimiento
    referenciaId: str
    claveOp: str
    idMovimiento: str = field(default_factory=lambda: f"MOV-{uuid.uuid4().hex[:8].upper()}")
    fechaHora: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

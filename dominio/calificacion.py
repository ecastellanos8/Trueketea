"""Entidad Calificacion y cálculo de Reputacion P2P."""
from dataclasses import dataclass, field
from decimal import Decimal
import uuid


@dataclass
class Calificacion:
    idTransaccion: str
    idEvaluador: str
    idEvaluado: str
    puntaje: int
    comentario: str = ""
    idCalificacion: str = field(default_factory=lambda: f"CAL-{uuid.uuid4().hex[:8].upper()}")

    def validarRango(self) -> bool:
        return 1 <= self.puntaje <= 5


@dataclass
class Reputacion:
    promedio: Decimal = Decimal("5.00")
    totalEvaluaciones: int = 0
    nivelConfianza: str = "INICIAL"

    def recalcular(self, calificacion: Calificacion) -> Decimal:
        if not calificacion.validarRango():
            raise ValueError("El puntaje debe estar entre 1 y 5.")
        suma_previa = self.promedio * Decimal(self.totalEvaluaciones)
        self.totalEvaluaciones += 1
        self.promedio = ((suma_previa + Decimal(calificacion.puntaje)) / Decimal(self.totalEvaluaciones)).quantize(
            Decimal("0.01")
        )
        return self.promedio

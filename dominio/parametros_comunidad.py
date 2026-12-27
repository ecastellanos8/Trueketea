"""Parámetros globales de la comunidad Trueketea."""
from dataclasses import dataclass
from decimal import Decimal


@dataclass
class ParametrosComunidad:
    idComunidad: str = "COM-001"
    nombreComunidad: str = "Comunidad Trueketea"
    saldoInicial: Decimal = Decimal("10.00")
    limiteCreditoNegativo: Decimal = Decimal("-20.00")
    limiteCreditoPositivo: Decimal = Decimal("100.00")
    maxPasosCiclo: int = 4
    avalesMinimos: int = 1

    def getSaldoInicial(self) -> Decimal:
        """Retorna el saldo inicial oficial en Decimal."""
        return self.saldoInicial

    def getLimiteNegativo(self) -> Decimal:
        """Retorna el límite de crédito negativo permitido."""
        return self.limiteCreditoNegativo

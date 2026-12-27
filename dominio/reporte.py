"""Entidad Reporte para moderación administrativa."""
from dataclasses import dataclass, field
import uuid


@dataclass
class Reporte:
    idTransaccion: str
    motivo: str
    estado: str = "ABIERTO"  # ABIERTO | EN_REVISION | RESUELTO | DESESTIMADO
    decisionAdmin: str = ""
    idReporte: str = field(default_factory=lambda: f"REP-{uuid.uuid4().hex[:8].upper()}")

    def resolver(self, idAdmin: str, decision: str) -> None:
        self.estado = "RESUELTO"
        self.decisionAdmin = f"[{idAdmin}] {decision}"

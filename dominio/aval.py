"""Entidad Aval para la red comunitaria de confianza."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import uuid


@dataclass
class Aval:
    idAvalador: str
    idAvalado: str
    comentario: str = ""
    estado: str = "VIGENTE"  # VIGENTE | REVOCADO
    fecha: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    idAval: str = field(default_factory=lambda: f"AVL-{uuid.uuid4().hex[:8].upper()}")

    def validarAval(self) -> bool:
        return self.estado == "VIGENTE" and self.idAvalador != self.idAvalado

    def revocar(self, motivo: str) -> None:
        self.estado = "REVOCADO"
        self.comentario = motivo

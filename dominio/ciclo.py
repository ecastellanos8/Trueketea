"""Entidades CicloIntercambio y Participacion (planificado para expansión en Sprint 2)."""
from dataclasses import dataclass, field
from typing import List
import uuid


@dataclass
class Participacion:
    idMiembro: str
    idOferta: str
    idNecesidad: str
    confirmada: bool = False
    idParticipacion: str = field(default_factory=lambda: f"PAR-{uuid.uuid4().hex[:8].upper()}")

    def marcarConfirmada(self) -> None:
        self.confirmada = True


@dataclass
class CicloIntercambio:
    participaciones: List[Participacion] = field(default_factory=list)
    estado: str = "PROPUESTO"
    idCiclo: str = field(default_factory=lambda: f"CIC-{uuid.uuid4().hex[:8].upper()}")

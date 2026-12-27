"""Clase base abstracta Publicacion para el catálogo comunitario."""
from abc import ABC
from dataclasses import dataclass, field
from decimal import Decimal
import uuid


@dataclass
class Publicacion(ABC):
    idMiembro: str
    titulo: str
    descripcion: str
    creditosEstimados: Decimal
    categoria: str = "General"
    estado: str = "ACTIVA"  # ACTIVA | PAUSADA
    idPublicacion: str = field(default_factory=lambda: f"PUB-{uuid.uuid4().hex[:8].upper()}")

    def publicar(self) -> None:
        self.estado = "ACTIVA"

    def pausar(self) -> None:
        self.estado = "PAUSADA"

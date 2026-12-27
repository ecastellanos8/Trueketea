"""Especialización Necesidad del catálogo de publicaciones."""
from dataclasses import dataclass
from decimal import Decimal
from dominio.publicacion import Publicacion


@dataclass
class Necesidad(Publicacion):
    urgencia: str = "MEDIA"
    fechaLimite: str = ""
    presupuestoMax: Decimal = Decimal("0.00")

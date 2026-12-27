"""Especialización Oferta del catálogo de publicaciones."""
from dataclasses import dataclass
from dominio.publicacion import Publicacion


@dataclass
class Oferta(Publicacion):
    modalidad: str = "PRESENCIAL"
    cupos: int = 1
    disponibilidad: str = "A convenir"

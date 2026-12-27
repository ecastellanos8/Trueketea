"""Entidades Miembro, Zona y Disponibilidad."""
from dataclasses import dataclass, field
from decimal import Decimal
from typing import List

from dominio.aval import Aval
from dominio.habilidad import Habilidad


@dataclass
class Zona:
    idZona: str
    nombre: str
    sector: str = ""


@dataclass
class Miembro:
    idMiembro: str
    nombre: str
    telefono: str
    zona: Zona
    habilidades: List[Habilidad] = field(default_factory=list)
    avales: List[Aval] = field(default_factory=list)
    reputacion: Decimal = Decimal("5.00")
    estadoCuenta: str = "ACTIVA"
    rol: str = "MIEMBRO"

    def agregarHabilidad(self, habilidad: Habilidad) -> None:
        self.habilidades.append(habilidad)

    def registrarAval(self, aval: Aval) -> None:
        self.avales.append(aval)

    def obtenerReputacion(self) -> Decimal:
        return self.reputacion

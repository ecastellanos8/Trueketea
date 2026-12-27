"""Entidad Habilidad para el perfil de talentos de cada miembro."""
from dataclasses import dataclass, field
import uuid


@dataclass
class Habilidad:
    nombre: str
    nivel: str = "INTERMEDIO"  # BASICO | INTERMEDIO | EXPERTO
    categoria: str = "General"
    idHabilidad: str = field(default_factory=lambda: f"HAB-{uuid.uuid4().hex[:8].upper()}")

    def actualizarNivel(self, nuevo_nivel: str) -> None:
        niveles_validos = {"BASICO", "INTERMEDIO", "EXPERTO"}
        if nuevo_nivel not in niveles_validos:
            raise ValueError(f"Nivel inválido: {nuevo_nivel}")
        self.nivel = nuevo_nivel

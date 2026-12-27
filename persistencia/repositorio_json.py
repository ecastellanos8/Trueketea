"""Repositorio local atómico para colecciones JSON cifradas (.json.enc)."""
from decimal import Decimal
import json
import os
from typing import Any, Dict

from persistencia.cifrado_integridad import ServicioCifradoIntegridad


def _serializar_default(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return str(obj)
    raise TypeError(f"Tipo no serializable a JSON: {type(obj).__name__}")


class RepositorioJSON:
    def __init__(self, carpeta_datos: str = "datos", servicio_cifrado: ServicioCifradoIntegridad | None = None) -> None:
        self.carpeta_datos = carpeta_datos
        os.makedirs(self.carpeta_datos, exist_ok=True)
        self.cifrado = servicio_cifrado or ServicioCifradoIntegridad()

    def _ruta(self, nombre_coleccion: str) -> str:
        return os.path.join(self.carpeta_datos, f"{nombre_coleccion}.json.enc")

    def guardar_coleccion(self, nombre_coleccion: str, datos: Dict[str, Any]) -> str:
        """Guarda una colección JSON cifrada con hash SHA-256 de forma atómica."""
        payload_plano = json.dumps(datos, default=_serializar_default, ensure_ascii=False, sort_keys=True)
        sobre = {
            "hashIntegridad": self.cifrado.calcular_sha256(payload_plano.encode("utf-8")),
            "datos": datos,
        }
        token = self.cifrado.cifrar(json.dumps(sobre, default=_serializar_default, ensure_ascii=False))
        ruta_final = self._ruta(nombre_coleccion)
        ruta_tmp = f"{ruta_final}.tmp"
        with open(ruta_tmp, "wb") as f:
            f.write(token)
        os.replace(ruta_tmp, ruta_final)
        return sobre["hashIntegridad"]

    def cargar_coleccion(self, nombre_coleccion: str) -> Dict[str, Any]:
        """Carga, descifra y valida la integridad SHA-256 de una colección."""
        ruta = self._ruta(nombre_coleccion)
        if not os.path.exists(ruta):
            return {}
        with open(ruta, "rb") as f:
            sobre = json.loads(self.cifrado.descifrar(f.read()))
        datos = sobre["datos"]
        payload_plano = json.dumps(datos, default=_serializar_default, ensure_ascii=False, sort_keys=True)
        hash_actual = self.cifrado.calcular_sha256(payload_plano.encode("utf-8"))
        if hash_actual != sobre["hashIntegridad"]:
            raise ValueError(f"Integridad comprometida en la colección {nombre_coleccion}.")
        return datos

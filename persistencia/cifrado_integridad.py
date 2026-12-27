"""Servicio de cifrado simétrico local (Fernet) y verificación de integridad SHA-256."""
import hashlib
from typing import Optional

try:
    from cryptography.fernet import Fernet
except ImportError:
    Fernet = None  # type: ignore


class ServicioCifradoIntegridad:
    def __init__(self, clave: Optional[bytes] = None) -> None:
        if Fernet is None:
            raise ImportError("Instala 'cryptography' con: pip install -r requirements.txt")
        self._clave = clave or Fernet.generate_key()
        self._fernet = Fernet(self._clave)

    @property
    def clave(self) -> bytes:
        return self._clave

    @staticmethod
    def calcular_sha256(contenido: bytes) -> str:
        return hashlib.sha256(contenido).hexdigest()

    def cifrar(self, texto_json: str) -> bytes:
        return self._fernet.encrypt(texto_json.encode("utf-8"))

    def descifrar(self, token: bytes) -> str:
        return self._fernet.decrypt(token).decode("utf-8")

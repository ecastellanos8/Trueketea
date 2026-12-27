"""Utilidades de presentación en consola para Trueketea."""
from typing import Any, Dict


def imprimir_respuesta_json(respuesta: Dict[str, Any]) -> None:
    estado = "ÉXITO" if respuesta.get("ok") else "ERROR"
    print("=" * 60)
    print(f"[TRUEKETEA | {estado}] Código: {respuesta.get('codigo')}")
    if respuesta.get("ok"):
        for k, v in (respuesta.get("datos") or {}).items():
            print(f"  - {k}: {v}")
    else:
        err = respuesta.get("error") or {}
        print(f"  Mensaje: {err.get('mensaje')}")
        print(f"  Detalle: {err.get('detalle')}")
    print("=" * 60)

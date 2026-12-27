"""Validador de contratos JSON entre Frontend CLI y Controlador."""
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, Tuple


def validar_peticion_json(peticion: Dict[str, Any]) -> Tuple[bool, str]:
    campos_obligatorios = ("accion", "claveOp", "sesion", "payload")
    for campo in campos_obligatorios:
        if campo not in peticion:
            return False, f"Falta el campo obligatorio '{campo}' en la petición JSON."
    if not isinstance(peticion["claveOp"], str) or not peticion["claveOp"].strip():
        return False, "El campo 'claveOp' debe ser una cadena no vacía."
    return True, ""


def parsear_decimal(valor: Any, nombre_campo: str = "monto") -> Decimal:
    if isinstance(valor, float):
        raise ValueError(f"No se permite float para '{nombre_campo}'; envía una cadena decimal exacta.")
    try:
        return Decimal(str(valor))
    except InvalidOperation as exc:
        raise ValueError(f"Valor decimal inválido para '{nombre_campo}': {valor}") from exc

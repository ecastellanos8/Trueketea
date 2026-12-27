"""Controlador central de aplicación basado en contratos JSON e idempotencia."""
from typing import Any, Dict

from controlador.validador_json import validar_peticion_json
from dominio.parametros_comunidad import ParametrosComunidad


class ControladorTrueketea:
    def __init__(self, parametros: ParametrosComunidad | None = None) -> None:
        self.parametros = parametros or ParametrosComunidad()
        self._bitacora_idempotencia: Dict[str, Dict[str, Any]] = {}

    def ejecutar(self, peticion: Dict[str, Any]) -> Dict[str, Any]:
        """Procesa un sobre JSON validando esquema e idempotencia por claveOp."""
        valido, detalle = validar_peticion_json(peticion)
        clave_op = str(peticion.get("claveOp", ""))
        if not valido:
            return {
                "ok": False,
                "codigo": "ERR_CONTRATO_JSON",
                "claveOp": clave_op,
                "datos": None,
                "error": {"mensaje": "Petición JSON inválida.", "detalle": detalle},
            }

        if clave_op in self._bitacora_idempotencia:
            return self._bitacora_idempotencia[clave_op]

        accion = peticion["accion"]
        if accion == "consultar_parametros":
            respuesta = {
                "ok": True,
                "codigo": "OK_PARAMETROS",
                "claveOp": clave_op,
                "datos": {
                    "comunidad": self.parametros.nombreComunidad,
                    "saldoInicial": str(self.parametros.getSaldoInicial()),
                    "limiteCreditoNegativo": str(self.parametros.getLimiteNegativo()),
                },
                "error": None,
            }
        else:
            respuesta = {
                "ok": False,
                "codigo": "ERR_ACCION_NO_IMPLEMENTADA",
                "claveOp": clave_op,
                "datos": None,
                "error": {
                    "mensaje": f"La acción '{accion}' aún está pendiente de implementación en el Sprint 1.",
                    "detalle": "Agrega el manejador correspondiente en ControladorTrueketea.",
                },
            }

        self._bitacora_idempotencia[clave_op] = respuesta
        return respuesta

"""Interfaz de usuario por terminal (Frontend CLI) desacoplada por contratos JSON."""
import uuid

from cli.formateador_terminal import imprimir_respuesta_json
from controlador.controlador_trueketea import ControladorTrueketea


class InterfazCLI:
    def __init__(self, controlador: ControladorTrueketea | None = None) -> None:
        self.controlador = controlador or ControladorTrueketea()

    def iniciar(self) -> None:
        print("Bienvenido a Trueketea (CLI v1.5)")
        while True:
            print("\n1. Consultar parámetros de la comunidad")
            print("0. Salir")
            opcion = input("Selecciona una opción: ").strip()
            if opcion == "1":
                peticion = {
                    "accion": "consultar_parametros",
                    "claveOp": f"op-{uuid.uuid4().hex[:8]}",
                    "sesion": {"idMiembro": "INVITADO", "rol": "MIEMBRO"},
                    "payload": {},
                }
                respuesta = self.controlador.ejecutar(peticion)
                imprimir_respuesta_json(respuesta)
            elif opcion == "0":
                print("Hasta luego.")
                break
            else:
                print("Opción no reconocida.")

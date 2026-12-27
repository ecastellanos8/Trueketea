"""Pruebas de integración de contratos JSON en ControladorTrueketea."""
import unittest

from controlador.controlador_trueketea import ControladorTrueketea


class TestFlujoCliJson(unittest.TestCase):
    def test_consultar_parametros_contrato_json(self):
        controlador = ControladorTrueketea()
        peticion = {
            "accion": "consultar_parametros",
            "claveOp": "op-test-param-001",
            "sesion": {"idMiembro": "USR-001", "rol": "MIEMBRO"},
            "payload": {},
        }
        resp = controlador.ejecutar(peticion)
        self.assertTrue(resp["ok"])
        self.assertEqual(resp["codigo"], "OK_PARAMETROS")
        self.assertEqual(resp["datos"]["saldoInicial"], "10.00")

    def test_contrato_json_invalido_retorna_error_controlado(self):
        controlador = ControladorTrueketea()
        resp = controlador.ejecutar({"accion": "consultar_parametros"})
        self.assertFalse(resp["ok"])
        self.assertEqual(resp["codigo"], "ERR_CONTRATO_JSON")


if __name__ == "__main__":
    unittest.main()

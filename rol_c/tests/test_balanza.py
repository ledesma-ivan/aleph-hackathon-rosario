import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from reportes import app
from rol_c.bot.balanza import calcular_faltante


class TestBalanza(unittest.TestCase):
    def test_calcula_diferencia_y_umbral(self):
        dato = calcular_faltante(49300, 43940)
        self.assertEqual(dato["faltante_kg"], 5360)
        self.assertAlmostEqual(dato["faltante_pct"], 10.8722, places=3)
        self.assertTrue(dato["anormal"])
        self.assertEqual(calcular_faltante(1000, 1000)["faltante_kg"], 0)
        self.assertEqual(calcular_faltante(1000, 1200)["faltante_kg"], 0)
        for valores in ((0, 1), (-1, 1), (1, 0)):
            with self.assertRaises(ValueError):
                calcular_faltante(*valores)

    def test_pesaje_persiste_como_reporte_pendiente(self):
        with tempfile.TemporaryDirectory() as temporal:
            with patch.dict(os.environ, {"REPORTES_DB": str(Path(temporal) / "db.sqlite3"),
                                         "BOT_TOKEN_INTERNO": "test-token"}):
                with TestClient(app) as cliente:
                    respuesta = cliente.post("/reportes/balanza", headers={
                        "Authorization": "Bearer test-token"}, json={
                            "evento_id": "dbac5e4e-f157-4a87-9eb1-b99a5e5a60a4",
                            "kg_carta": 49300, "kg_balanza": 43940,
                            "lat": -31.25, "lon": -61.49})
                    self.assertEqual(respuesta.status_code, 200, respuesta.text)
                    registro = cliente.get("/reportes/pendientes", headers={
                        "Authorization": "Bearer test-token"}).json()[0]
        self.assertEqual(registro["tipo"], "balanza")
        self.assertEqual(registro["faltante_kg"], 5360)


if __name__ == "__main__":
    unittest.main()

import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

from fastapi.testclient import TestClient

from reportes import app


class TestReportesPersistencia(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tempdir.name) / "reportes.sqlite3"
        self.env = patch.dict(os.environ, {
            "REPORTES_DB": str(self.db_path),
            "BOT_TOKEN_INTERNO": "token-de-prueba",
        })
        self.env.start()
        self.encabezados = {"Authorization": "Bearer token-de-prueba"}

    def tearDown(self):
        self.env.stop()
        self.tempdir.cleanup()

    def test_reporte_del_bot_queda_pendiente_y_sobrevive_a_reabrir_la_api(self):
        evento_id = UUID("dbac5e4e-f157-4a87-9eb1-b99a5e5a60a4")
        datos = {
            "evento_id": str(evento_id),
            "lat": -31.2503,
            "lon": -61.4917,
            "tipo": "boquilleo",
            "origen": "telegram",
            "usuario": "42",
            "ts": "2026-11-28T12:00:00-03:00",
        }
        with TestClient(app) as cliente:
            respuesta = cliente.post("/reportes", json=datos, headers=self.encabezados)
            self.assertEqual(respuesta.status_code, 200, respuesta.text)
            self.assertEqual(respuesta.json(), {"evento_id": str(evento_id), "estado": "RECIBIDO"})

            pendientes = cliente.get("/reportes/pendientes", headers=self.encabezados).json()
            self.assertEqual(len(pendientes), 1)
            self.assertEqual(pendientes[0]["evento_id"], str(evento_id))
            self.assertEqual(pendientes[0]["tipo"], "boquilleo")
            self.assertEqual(pendientes[0]["estado"], "PENDIENTE_DE_VERIFICACION")
            self.assertEqual(pendientes[0]["lat"], -31.2503)
            self.assertEqual(pendientes[0]["lon"], -61.4917)

        with TestClient(app) as cliente_reiniciado:
            despues_de_reiniciar = cliente_reiniciado.get(
                "/reportes/pendientes", headers=self.encabezados).json()
        self.assertEqual(despues_de_reiniciar, pendientes)

    def test_reintento_con_el_mismo_uuid_no_duplica_el_reporte(self):
        datos = {
            "evento_id": "dbac5e4e-f157-4a87-9eb1-b99a5e5a60a4",
            "lat": -31.2503,
            "lon": -61.4917,
            "tipo": "boquilleo",
            "origen": "telegram",
        }
        with TestClient(app) as cliente:
            primera = cliente.post("/reportes", json=datos, headers=self.encabezados)
            reintento = cliente.post("/reportes", json=datos, headers=self.encabezados)
            self.assertEqual(primera.status_code, 200, primera.text)
            self.assertEqual(reintento.status_code, 200, reintento.text)
            pendientes = cliente.get("/reportes/pendientes", headers=self.encabezados).json()
            self.assertEqual(len(pendientes), 1)
            self.assertTrue(pendientes[0]["ts"].endswith("Z"))

    def test_actualiza_la_base_anterior_sin_perder_reportes(self):
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("""CREATE TABLE reportes (
                evento_id TEXT PRIMARY KEY, corredor TEXT NOT NULL, tipo TEXT NOT NULL,
                recibido_utc TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
            db.execute("INSERT INTO reportes (evento_id, corredor, tipo) VALUES (?, ?, ?)",
                       ("evento-anterior", "RN 11", "ataque"))

        datos = {
            "evento_id": "dbac5e4e-f157-4a87-9eb1-b99a5e5a60a4",
            "lat": -31.2503,
            "lon": -61.4917,
            "tipo": "boquilleo",
            "origen": "telegram",
        }
        with TestClient(app) as cliente:
            respuesta = cliente.post("/reportes", json=datos, headers=self.encabezados)
            self.assertEqual(respuesta.status_code, 200, respuesta.text)
            pendientes = cliente.get("/reportes/pendientes", headers=self.encabezados).json()

        ids = {reporte["evento_id"] for reporte in pendientes}
        self.assertEqual(ids, {"evento-anterior", datos["evento_id"]})

    def test_consultar_pendientes_sin_token_no_expone_ubicaciones(self):
        with TestClient(app) as cliente:
            respuesta = cliente.get("/reportes/pendientes")
        self.assertEqual(respuesta.status_code, 401)

    def test_mapa_raiz_no_consulta_pendientes_sin_autenticacion_desde_el_navegador(self):
        with TestClient(app) as cliente:
            pagina = cliente.get("/mapa").text
        self.assertNotIn("/reportes/pendientes", pagina)


if __name__ == "__main__":
    unittest.main()

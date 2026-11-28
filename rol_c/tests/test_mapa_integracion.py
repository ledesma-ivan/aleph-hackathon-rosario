import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from rol_c.mapa import app as mapa
from rol_c.mapa.evidencia import cargar_incidentes, resumen_kpis


class TestMapaIntegracion(unittest.TestCase):
    def setUp(self):
        self.reportes_originales = list(mapa._reportes)
        self.vistos_originales = set(mapa._vistos_api)
        mapa._reportes[:] = self.reportes_originales[:6]
        mapa._vistos_api.clear()

    def tearDown(self):
        mapa._reportes[:] = self.reportes_originales
        mapa._vistos_api.clear()
        mapa._vistos_api.update(self.vistos_originales)

    def test_mapa_importa_reportes_pendientes_de_sqlite_aunque_este_en_demo(self):
        evento_id = "dbac5e4e-f157-4a87-9eb1-b99a5e5a60a4"
        solicitudes = []
        pendientes = [{
            "evento_id": evento_id,
            "tipo": "boquilleo",
            "estado": "PENDIENTE_DE_VERIFICACION",
            "lat": -31.2503,
            "lon": -61.4917,
            "origen": "telegram",
            "ts": "2026-11-28T15:00:00+00:00",
        }]
        original = httpx.AsyncClient

        def responder(request):
            solicitudes.append(request)
            return httpx.Response(200, json=pendientes)

        transporte = httpx.MockTransport(responder)

        def cliente_backend(*args, **kwargs):
            kwargs["transport"] = transporte
            return original(*args, **kwargs)

        with patch.dict(os.environ, {
            "MODO_DEMO": "1",
            "API_URL": "http://backend.test",
            "BOT_TOKEN_INTERNO": "secreto-local",
        }), patch.object(mapa.httpx, "AsyncClient", side_effect=cliente_backend):
            with TestClient(mapa.app) as cliente:
                primera = cliente.get("/api/reportes").json()
                segunda = cliente.get("/api/reportes").json()

        cargados = [x for x in segunda if x.get("evento_id") == evento_id]
        self.assertEqual(len(cargados), 1)
        self.assertEqual(cargados[0]["estado"], "PENDIENTE_DE_VERIFICACION")
        self.assertEqual((cargados[0]["lat"], cargados[0]["lon"]), (-31.2503, -61.4917))
        self.assertEqual(len([x for x in primera if x.get("evento_id") == evento_id]), 1)
        self.assertEqual(len(solicitudes), 2)
        self.assertTrue(solicitudes[0].url.path.endswith("/reportes/pendientes"))
        self.assertEqual(solicitudes[0].headers["Authorization"], "Bearer secreto-local")

    def test_mapa_publica_el_antecedente_de_rafaela_cofco_para_mostrarlo(self):
        evidencia = {
            "antecedentes_locales": [{
                "localidad": "Pueblo Andino",
                "fecha_hecho": "2026-08-29",
                "fuente_url": "https://example.test/antecedente",
                "precision_geografica": "localidad",
            }],
            "tramos_criticos": [],
            "estado": "CON_ANTECEDENTES",
            "localidades_coincidentes": ["Pueblo Andino"],
        }
        datos = {"geometria": {"type": "LineString", "coordinates": [[-61.4, -31.2], [-60.7, -32.7]]},
                 "antecedentes": evidencia}
        original = httpx.AsyncClient
        transporte = httpx.MockTransport(
            lambda request: httpx.Response(200, json=datos))

        def cliente_backend(*args, **kwargs):
            kwargs["transport"] = transporte
            return original(*args, **kwargs)

        with patch.dict(os.environ, {"API_URL": "http://backend.test"}), \
             patch.object(mapa.httpx, "AsyncClient", side_effect=cliente_backend):
            with TestClient(mapa.app) as cliente:
                respuesta = cliente.get("/api/antecedentes/rafaela-cofco-pgsm")

        self.assertEqual(respuesta.status_code, 200, respuesta.text)
        resultado = respuesta.json()
        self.assertEqual(resultado["antecedentes"]["antecedentes_locales"][0]["localidad"], "Pueblo Andino")
        self.assertEqual(resultado["antecedentes"]["antecedentes_locales"][0]["fecha_hecho"], "2026-08-29")
        self.assertEqual(resultado["antecedentes"]["antecedentes_locales"][0]["fuente_url"],
                         "https://example.test/antecedente")

    def test_evidencia_publicada_y_kpis_no_inventan_datos(self):
        with TestClient(mapa.app) as cliente:
            casos = cliente.get("/api/evidencia").json()
            kpis = cliente.get("/api/kpis").json()
        andino = next(x for x in casos if x["id"] == "AND-20260829-01")
        circunvalacion = next(x for x in casos if x["id"] == "ROS-20231030-01")
        self.assertEqual(andino["faltante_kg"], "5360")
        self.assertTrue(andino["fuente_url"].startswith("https://"))
        self.assertTrue(andino["coordenada_es_referencia"])
        self.assertEqual(circunvalacion["precision_geografica"], "corredor")
        self.assertIsNone(kpis["camiones_activos"])
        self.assertIsNone(kpis["toneladas_protegidas"])
        self.assertGreaterEqual(kpis["kilos_en_incidentes_documentados"], 5360)

    def test_csv_vacio_y_alertas_sin_telemetria(self):
        with tempfile.TemporaryDirectory() as temporal:
            csv = Path(temporal) / "sin_datos.csv"
            csv.write_text("id,fuente_url\n", encoding="utf-8")
            self.assertEqual(cargar_incidentes(csv), [])
        resumen = resumen_kpis([{"origen": "seed"}], [])
        self.assertIsNone(resumen["camiones_activos"])
        self.assertEqual(resumen["alertas_en_vivo"], 0)
        self.assertIsNone(resumen["toneladas_protegidas"])

    def test_antecedentes_usa_fixture_local_si_backend_no_responde(self):
        cache = mapa._cache_antecedentes
        mapa._cache_antecedentes = None
        try:
            publicados = [
                {"localidad": "San Lorenzo", "fecha_hecho": "2024-04-23",
                 "fuente_url": "https://example.test/san-lorenzo",
                 "precision_geografica": "localidad", "descripcion": "Hecho local"},
                {"localidad": "Pueblo Andino", "fecha_hecho": "2026-08-29",
                 "fuente_url": "https://example.test/pueblo-andino",
                 "precision_geografica": "localidad", "descripcion": "Hecho local"},
                {"localidad": "Rosario", "corredor": "Avenida de Circunvalación",
                 "fecha_hecho": "2023-10-30", "fuente_url": "https://example.test/rosario",
                 "precision_geografica": "corredor", "descripcion": "Hecho de corredor"},
            ]
            with patch.dict(os.environ, {"API_URL": "http://127.0.0.1:9"}), \
                 patch.object(mapa, "cargar_incidentes", return_value=publicados):
                with TestClient(mapa.app) as cliente:
                    resultado = cliente.get("/api/antecedentes/rafaela-cofco-pgsm").json()
            self.assertEqual(resultado["procedencia_datos"], "demo_local")
            self.assertTrue(resultado["geometria"]["features"])
            self.assertEqual(resultado["localidades_coincidentes"], ["San Lorenzo"])
            self.assertEqual(
                [caso["localidad"] for caso in resultado["antecedentes"]["antecedentes_locales"]],
                ["San Lorenzo"],
            )
            self.assertEqual(resultado["antecedentes"]["tramos_criticos"], [])
            self.assertIn("ruta de demo", resultado["detalle_fallback"])
        finally:
            mapa._cache_antecedentes = cache

    def test_mapa_etiqueta_la_fuente_de_demo_local(self):
        with TestClient(mapa.app) as cliente:
            pagina = cliente.get("/").text
        self.assertIn("procedencia_datos === 'demo_local'", pagina)
        self.assertIn("Datos de demo local; no confirma la ruta Rafaela → COFCO.", pagina)


if __name__ == "__main__":
    unittest.main()

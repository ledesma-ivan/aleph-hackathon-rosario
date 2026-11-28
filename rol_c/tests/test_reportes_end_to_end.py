import asyncio
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

from reportes import app as backend
from rol_c.bot import clientes, reportes as bot_reportes
from rol_c.mapa import app as mapa


class TestReporteTelegramSQLiteMapa(unittest.TestCase):
    def test_callback_de_telegram_aparece_en_mapa_y_se_recupera_tras_reiniciar(self):
        with tempfile.TemporaryDirectory() as temporal:
            db_path = Path(temporal) / "reportes.sqlite3"
            variables = {
                "REPORTES_DB": str(db_path),
                "BOT_TOKEN_INTERNO": "token-e2e",
                "API_URL": "http://backend.test",
                "MODO_DEMO": "1",
            }
            reportes_originales = list(mapa._reportes)
            vistos_originales = set(mapa._vistos_api)
            semillas = reportes_originales[:6]
            original_async_client = httpx.AsyncClient

            def cliente_backend(*args, **kwargs):
                kwargs["transport"] = httpx.ASGITransport(app=backend)
                return original_async_client(*args, **kwargs)

            async def presionar_reportar():
                mensaje = SimpleNamespace(reply_text=AsyncMock())
                consulta = SimpleNamespace(
                    data="ataque:boquilleo",
                    answer=AsyncMock(),
                    message=mensaje,
                    from_user=SimpleNamespace(id=42),
                )
                contexto = SimpleNamespace(user_data={"ultima_ubicacion": (-31.2503, -61.4917)})
                await bot_reportes.callback_ataque(
                    SimpleNamespace(callback_query=consulta), contexto)
                return mensaje

            try:
                with patch.dict(os.environ, variables), \
                     patch.object(clientes.httpx, "AsyncClient", side_effect=cliente_backend):
                    asyncio.run(presionar_reportar())

                    mapa._reportes[:] = semillas
                    mapa._vistos_api.clear()
                    with TestClient(mapa.app) as mapa_activo:
                        respuesta = mapa_activo.get("/api/reportes")
                        self.assertEqual(respuesta.status_code, 200)
                        marcador = next(x for x in respuesta.json()
                                        if (x.get("lat"), x.get("lon"), x.get("tipo")) ==
                                        (-31.2503, -61.4917, "boquilleo"))
                        evento_id = marcador["evento_id"]
                        self.assertEqual(marcador["estado"], "PENDIENTE_DE_VERIFICACION")
                        self.assertEqual((marcador["lat"], marcador["lon"]), (-31.2503, -61.4917))

                    # Reabrir la API y reiniciar el estado en memoria del mapa.
                    with TestClient(backend) as backend_reiniciado:
                        guardado = backend_reiniciado.get(
                            "/reportes/pendientes",
                            headers={"Authorization": "Bearer token-e2e"},
                        ).json()
                    self.assertEqual(guardado[0]["evento_id"], evento_id)

                    mapa._reportes[:] = semillas
                    mapa._vistos_api.clear()
                    with TestClient(mapa.app) as mapa_reiniciado:
                        visibles_tras_reinicio = mapa_reiniciado.get("/api/reportes").json()
                    restaurado = [x for x in visibles_tras_reinicio if x.get("evento_id") == evento_id]
                    self.assertEqual(len(restaurado), 1)
                    self.assertEqual(restaurado[0]["estado"], "PENDIENTE_DE_VERIFICACION")
            finally:
                mapa._reportes[:] = reportes_originales
                mapa._vistos_api.clear()
                mapa._vistos_api.update(vistos_originales)


if __name__ == "__main__":
    unittest.main()

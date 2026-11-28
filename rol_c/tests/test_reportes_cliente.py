import asyncio
import json
import unittest
from unittest.mock import patch

import httpx

from rol_c.bot import clientes


class TestClienteReportes(unittest.TestCase):
    def test_el_boton_envia_el_reporte_al_backend_con_token_y_uuid(self):
        evento_id = "dbac5e4e-f157-4a87-9eb1-b99a5e5a60a4"
        recibidas = []
        original = httpx.AsyncClient

        def recibir(request):
            recibidas.append(request)
            return httpx.Response(200, json={"evento_id": evento_id, "estado": "RECIBIDO"})

        transport = httpx.MockTransport(recibir)

        def cliente_con_backend(*args, **kwargs):
            kwargs["transport"] = transport
            return original(*args, **kwargs)

        with patch.dict("os.environ", {
            "MODO_DEMO": "1",
            "API_URL": "http://backend.test",
            "BOT_TOKEN_INTERNO": "secreto-local",
        }), patch.object(clientes.httpx, "AsyncClient", side_effect=cliente_con_backend):
            enviado = asyncio.run(clientes.enviar_reporte(
                -31.2503, -61.4917, "boquilleo", 42,
                origen="telegram", evento_id=evento_id,
            ))

        self.assertTrue(enviado)
        self.assertEqual(len(recibidas), 1)
        solicitud = recibidas[0]
        self.assertEqual(str(solicitud.url), "http://backend.test/reportes")
        self.assertEqual(solicitud.headers["Authorization"], "Bearer secreto-local")
        self.assertEqual(json.loads(solicitud.content), {
            "evento_id": evento_id,
            "lat": -31.2503,
            "lon": -61.4917,
            "tipo": "boquilleo",
            "origen": "telegram",
            "usuario": "42",
        })


if __name__ == "__main__":
    unittest.main()

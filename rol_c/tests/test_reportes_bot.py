import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from rol_c.bot import reportes


class TestReportesBot(unittest.TestCase):
    def test_reintento_reutiliza_el_uuid_y_confirma_solo_despues_de_guardar(self):
        intentos = []

        async def enviar(lat, lon, tipo, user_id, origen="telegram", evento_id=None):
            intentos.append((lat, lon, tipo, user_id, origen, evento_id))
            return len(intentos) == 2

        async def ejecutar():
            contexto = SimpleNamespace(user_data={"ultima_ubicacion": (-31.2503, -61.4917)})
            mensaje = SimpleNamespace(reply_text=AsyncMock())
            with patch.object(reportes, "enviar_reporte", side_effect=enviar):
                await reportes._mandar(mensaje, contexto, "boquilleo", 42)
                uuid_pendiente = contexto.user_data["reporte_reintentable"]["evento_id"]
                await reportes._mandar(mensaje, contexto, "boquilleo", 42)
            return contexto, mensaje, uuid_pendiente

        contexto, mensaje, uuid_pendiente = asyncio.run(ejecutar())

        self.assertEqual(intentos[0][5], uuid_pendiente)
        self.assertEqual(intentos[1][5], uuid_pendiente)
        self.assertNotIn("reporte_reintentable", contexto.user_data)
        respuestas = [llamada.args[0] for llamada in mensaje.reply_text.await_args_list]
        self.assertIn("no quedó registrado", respuestas[0])
        self.assertIn("Reporte enviado", respuestas[1])


if __name__ == "__main__":
    unittest.main()

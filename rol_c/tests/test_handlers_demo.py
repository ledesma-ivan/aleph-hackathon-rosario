import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from rol_c.bot import callbacks
from rol_c.bot.balanza import comando_balanza


class TestHandlersDemo(unittest.TestCase):
    def test_botones_casos_actualizan_plan_local(self):
        for callback, estado in ((callbacks.callback_demo_a, "EN_VENTANA"),
                                  (callbacks.callback_demo_b, "MUY_TEMPRANO_MULTA")):
            mensaje = SimpleNamespace(reply_text=AsyncMock())
            update = SimpleNamespace(effective_message=mensaje)
            contexto = SimpleNamespace(user_data={})
            async def ejecutar():
                with patch.object(callbacks, "avisar_terminal", new=AsyncMock(return_value="ok")), \
                     patch.object(callbacks, "enviar_parada", new=AsyncMock()):
                    await callback(update, contexto)
            asyncio.run(ejecutar())
            self.assertEqual(contexto.user_data["plan"]["estado_stop"], estado)
            self.assertIn("datos locales de demo", mensaje.reply_text.await_args.args[0])

    def test_comando_balanza_persiste_reporte(self):
        mensaje = SimpleNamespace(reply_text=AsyncMock())
        update = SimpleNamespace(effective_message=mensaje, effective_user=SimpleNamespace(id=7))
        contexto = SimpleNamespace(args=["49300", "43940"], user_data={})
        async def ejecutar():
            with patch("rol_c.bot.balanza.enviar_balanza", new=AsyncMock(return_value=True)) as enviar:
                await comando_balanza(update, contexto)
                return enviar
        enviar = asyncio.run(ejecutar())
        self.assertEqual(enviar.await_args.args[0]["faltante_kg"], 5360)
        self.assertIn("5.360 kg", mensaje.reply_text.await_args.args[0])


if __name__ == "__main__":
    unittest.main()

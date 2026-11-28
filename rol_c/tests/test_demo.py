import unittest
from datetime import datetime, timedelta

from rol_c.bot.clientes import consultar_motor_demo
from rol_c.bot.paradas import seleccionar_parada


class TestDemo(unittest.TestCase):
    def test_casos_locales_representan_ventana_y_multa_temprana(self):
        base = datetime.fromisoformat("2026-11-29T14:00:00-03:00")
        fin = base + timedelta(hours=1)
        a = consultar_motor_demo("COFCO_PGSM", base.isoformat(), fin.isoformat(),
                                 "2026-11-29T12:23:00-03:00")
        b_ini = base.replace(hour=4)
        b_fin = b_ini + timedelta(hours=1)
        b_salida = b_ini - timedelta(hours=2, minutes=30) - timedelta(minutes=89) + timedelta(minutes=40)
        b = consultar_motor_demo("UNIDAD_6", b_ini.isoformat(), b_fin.isoformat(), b_salida.isoformat())
        self.assertEqual(a["estado_stop"], "EN_VENTANA")
        self.assertEqual(b["estado_stop"], "MUY_TEMPRANO_MULTA")
        self.assertEqual(a["procedencia_datos"], "demo_local")
        self.assertEqual(a["clima"], "SIN_DATOS")
        b["turno_inicio"] = b_ini.isoformat()
        parada = seleccionar_parada(b, "UNIDAD_6")
        self.assertEqual(parada["estado"], "por_verificar")
        self.assertGreaterEqual(parada["espera_min"], 25)


if __name__ == "__main__":
    unittest.main()

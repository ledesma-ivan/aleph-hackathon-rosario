import unittest

from rol_b.salida import (
    EN_VENTANA,
    MUY_TEMPRANO_MULTA,
    TARDE_FUERA_TURNO,
    calcular_salida,
)


def entrada(**cambios):
    base = {
        "origen": "Rosario centro",
        "terminal": "COFCO_PGSM",
        "turno_inicio": "2026-11-28T14:00:00-03:00",
        "turno_fin": "2026-11-28T16:00:00-03:00",
        "margen_demora_min": 30,
        "hora_salida_probada": None,
        "tiempo_viaje_min_opcional": 90,
    }
    base.update(cambios)
    return base


class TestSalida(unittest.TestCase):
    def test_sugerida_sin_probada_queda_sin_evaluar(self):
        r = calcular_salida(entrada())
        self.assertEqual(r["hora_sugerida_salida"], "2026-11-28T12:30:00-03:00")
        self.assertEqual(r["rango_llegada"], {
            "desde": "2026-11-28T14:00:00-03:00", "hasta": "2026-11-28T14:30:00-03:00"})
        self.assertIsNone(r["estado_stop"])
        self.assertTrue(r["motivo_alerta"].startswith("SIN_EVALUAR"))

    def test_llegada_en_franja(self):
        r = calcular_salida(entrada(hora_salida_probada="2026-11-28T12:45:00-03:00"))
        self.assertEqual(r["estado_stop"], EN_VENTANA)
        self.assertIsNone(r["motivo_alerta"])
        self.assertEqual(r["rango_llegada"]["desde"], "2026-11-28T14:15:00-03:00")

    def test_llegada_anticipada(self):
        r = calcular_salida(entrada(hora_salida_probada="2026-11-28T11:00:00-03:00"))
        self.assertEqual(r["estado_stop"], MUY_TEMPRANO_MULTA)
        self.assertIn("antes del inicio", r["motivo_alerta"])

    def test_llegada_tarde(self):
        r = calcular_salida(entrada(hora_salida_probada="2026-11-28T15:00:00-03:00"))
        self.assertEqual(r["estado_stop"], TARDE_FUERA_TURNO)
        self.assertIn("después del fin", r["motivo_alerta"])

    def test_demora_maxima_la_saca_de_la_franja(self):
        # llega 15:45, con 30 min de demora serían 16:15 > 16:00
        r = calcular_salida(entrada(hora_salida_probada="2026-11-28T14:15:00-03:00"))
        self.assertEqual(r["estado_stop"], TARDE_FUERA_TURNO)
        self.assertIn("demora máxima", r["motivo_alerta"])

    def test_viaje_cruza_medianoche(self):
        r = calcular_salida(entrada(
            turno_inicio="2026-11-28T23:30:00-03:00",
            turno_fin="2026-11-29T01:30:00-03:00",
            margen_demora_min=20,
            tiempo_viaje_min_opcional=120,
            hora_salida_probada="2026-11-28T22:00:00-03:00",
        ))
        self.assertEqual(r["hora_sugerida_salida"], "2026-11-28T21:30:00-03:00")
        self.assertEqual(r["rango_llegada"], {
            "desde": "2026-11-29T00:00:00-03:00", "hasta": "2026-11-29T00:20:00-03:00"})
        self.assertEqual(r["estado_stop"], EN_VENTANA)

    def test_margen_supera_ventana(self):
        r = calcular_salida(entrada(turno_fin="2026-11-28T14:30:00-03:00", margen_demora_min=45))
        self.assertIn("el rango completo de llegada no entra", r["motivo_alerta"])

    def test_campos_pendientes_en_null(self):
        r = calcular_salida(entrada())
        for campo in ("hora_cruce_anillo_30km", "parada_segura", "ruta_geojson",
                      "riesgo_boquilleo", "puntos_riesgo_ruta"):
            self.assertIsNone(r[campo], campo)

    def test_errores_de_entrada(self):
        with self.assertRaises(ValueError):
            calcular_salida(entrada(tiempo_viaje_min_opcional=None))
        with self.assertRaises(ValueError):
            calcular_salida(entrada(turno_inicio="2026-11-28T14:00:00"))  # sin zona horaria
        with self.assertRaises(ValueError):
            calcular_salida(entrada(turno_fin="2026-11-28T13:00:00-03:00"))  # fin antes que inicio


if __name__ == "__main__":
    unittest.main()

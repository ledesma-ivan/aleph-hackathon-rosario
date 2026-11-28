import unittest

from rol_b.ruta import RutaNoDisponible, resolver_origen
from rol_b.salida import calcular_salida

GEOMETRIA = {"type": "LineString", "coordinates": [[-61.4917, -31.2503], [-60.723444, -32.694889]]}


def entrada(**cambios):
    base = {
        "origen": [-31.2503, -61.4917],
        "terminal": "COFCO_PGSM",
        "turno_inicio": "2026-11-28T14:00:00-03:00",
        "turno_fin": "2026-11-28T16:00:00-03:00",
        "margen_demora_min": 30,
        "hora_salida_probada": None,
        "tiempo_viaje_min_opcional": None,
    }
    base.update(cambios)
    return base


def osrm_ok(origen, destino):
    osrm_ok.llamada = (origen, destino)
    return {"duracion_s": 9_910, "distancia_m": 223_900, "geometria": GEOMETRIA}


def osrm_caido(origen, destino):
    raise RutaNoDisponible("OSRM no respondió con una ruta válida")


class TestRuta(unittest.TestCase):
    def test_tiempo_y_geojson_desde_osrm(self):
        r = calcular_salida(entrada(), obtener_ruta=osrm_ok)
        self.assertEqual(r["tiempo_viaje_min"], 166)  # 9910 s redondeado hacia arriba
        self.assertEqual(r["hora_sugerida_salida"], "2026-11-28T11:14:50-03:00")
        self.assertEqual(r["ruta_geojson"]["type"], "Feature")
        self.assertEqual(r["ruta_geojson"]["geometry"], GEOMETRIA)
        self.assertEqual(r["ruta_geojson"]["properties"]["distancia_km"], 223.9)
        self.assertEqual(osrm_ok.llamada, ((-31.2503, -61.4917), (-32.694889, -60.723444)))

    def test_llegada_en_los_ultimos_segundos_del_turno(self):
        def ruta(origen, destino):
            return {**osrm_ok(origen, destino), "duracion_s": 9642.3}

        r = calcular_salida(entrada(hora_salida_probada="2026-11-28T13:19:10-03:00",
                                    margen_demora_min=0), obtener_ruta=ruta)
        self.assertEqual(r["tiempo_viaje_min"], 161)
        self.assertEqual(r["rango_llegada"]["desde"], "2026-11-28T15:59:52-03:00")
        self.assertEqual(r["estado_stop"], "EN_VENTANA")

    def test_manual_tiene_prioridad_pero_igual_devuelve_ruta(self):
        r = calcular_salida(entrada(tiempo_viaje_min_opcional=200), obtener_ruta=osrm_ok)
        self.assertEqual(r["tiempo_viaje_min"], 200)
        self.assertIsNotNone(r["ruta_geojson"])

    def test_osrm_caido_con_manual_usa_respaldo(self):
        r = calcular_salida(entrada(tiempo_viaje_min_opcional=90), obtener_ruta=osrm_caido)
        self.assertEqual(r["tiempo_viaje_min"], 90)
        self.assertIsNone(r["ruta_geojson"])
        self.assertIn("se usa el tiempo manual", r["motivo_alerta"])

    def test_osrm_caido_sin_manual_falla(self):
        with self.assertRaises(RutaNoDisponible):
            calcular_salida(entrada(), obtener_ruta=osrm_caido)

    def test_origen_por_nombre_conocido(self):
        self.assertEqual(resolver_origen("  Rafaela "), (-31.2503, -61.4917))
        self.assertIsNone(resolver_origen("Pueblo desconocido"))

    def test_origen_sin_coordenadas_y_sin_manual_falla(self):
        with self.assertRaises(ValueError):
            calcular_salida(entrada(origen="Pueblo desconocido"), obtener_ruta=osrm_ok)

    def test_terminal_fuera_del_catalogo(self):
        with self.assertRaises(ValueError):
            calcular_salida(entrada(terminal="TERM_X"), obtener_ruta=osrm_ok)

    def test_coordenadas_invalidas(self):
        with self.assertRaises(ValueError):
            calcular_salida(entrada(origen=[-61.4917, -231.0]), obtener_ruta=osrm_ok)

    def test_salida_sugerida_queda_en_ventana(self):
        r = calcular_salida(entrada(), obtener_ruta=osrm_ok)
        self.assertEqual(r["estado_stop"], "EN_VENTANA")
        self.assertNotIn("SIN_EVALUAR", r["motivo_alerta"])
        # salida 11:14, llegada 14:00: el cruce cae entre ambas y es distinto de la llegada
        cruce = r["hora_cruce_anillo_30km"]
        self.assertIsNotNone(cruce)
        self.assertLess(r["hora_sugerida_salida"], cruce)
        self.assertLess(cruce, r["rango_llegada"]["desde"])

    # Con osrm_ok: 166 min de viaje y la ruta entra al anillo a ~83 % del recorrido (~138 min).
    def test_stop_muy_temprano_por_cruce_del_anillo(self):
        # sale 09:00 -> cruza ~11:18, antes del límite 12:00 (14:00 - 2 h)
        r = calcular_salida(entrada(hora_salida_probada="2026-11-28T09:00:00-03:00"), obtener_ruta=osrm_ok)
        self.assertEqual(r["estado_stop"], "MUY_TEMPRANO_MULTA")
        self.assertIn("más de 2 h antes", r["motivo_alerta"])

    def test_llega_antes_del_turno_pero_cruza_dentro_del_limite(self):
        # sale 10:00 -> cruza ~12:18 (permitido) y llega 12:46, antes de las 14:00
        r = calcular_salida(entrada(hora_salida_probada="2026-11-28T10:00:00-03:00"), obtener_ruta=osrm_ok)
        self.assertEqual(r["estado_stop"], "EN_VENTANA")
        self.assertIn("antes del inicio del turno", r["motivo_alerta"])

    def test_stop_tarde_fuera_de_turno(self):
        # sale 13:30 -> llega 16:16, después de las 16:00
        r = calcular_salida(entrada(hora_salida_probada="2026-11-28T13:30:00-03:00"), obtener_ruta=osrm_ok)
        self.assertEqual(r["estado_stop"], "TARDE_FUERA_TURNO")
        self.assertIn("después del fin", r["motivo_alerta"])

    def test_stop_tarde_por_demora_maxima(self):
        # sale 13:00 -> llega 15:46, con 30 min de demora 16:16
        r = calcular_salida(entrada(hora_salida_probada="2026-11-28T13:00:00-03:00"), obtener_ruta=osrm_ok)
        self.assertEqual(r["estado_stop"], "TARDE_FUERA_TURNO")
        self.assertIn("demora máxima", r["motivo_alerta"])

    def test_sin_ruta_no_hay_cruce(self):
        r = calcular_salida(entrada(origen="Pueblo desconocido", tiempo_viaje_min_opcional=90),
                            obtener_ruta=osrm_ok)
        self.assertIsNone(r["hora_cruce_anillo_30km"])
        self.assertIn("falta la hora de cruce", r["motivo_alerta"])

    def test_probar_la_sugerida_con_duracion_fraccionaria_llega_justo_al_inicio(self):
        # OSRM devuelve segundos con decimales (caso real: 9642,6 s Rafaela -> COFCO PGSM)
        def osrm_fraccion(origen, destino):
            return {"duracion_s": 9_642.6, "distancia_m": 223_900, "geometria": GEOMETRIA}

        sugerida = calcular_salida(entrada(), obtener_ruta=osrm_fraccion)["hora_sugerida_salida"]
        r = calcular_salida(entrada(hora_salida_probada=sugerida), obtener_ruta=osrm_fraccion)
        self.assertEqual(r["rango_llegada"]["desde"], "2026-11-28T14:00:00-03:00")
        self.assertEqual(r["estado_stop"], "EN_VENTANA")
        self.assertIsNone(r["motivo_alerta"])
        self.assertEqual(r["tiempo_viaje_min"], 161)


if __name__ == "__main__":
    unittest.main()

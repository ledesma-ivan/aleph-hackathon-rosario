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
        self.assertEqual(r["hora_sugerida_salida"], "2026-11-28T11:14:00-03:00")
        self.assertEqual(r["ruta_geojson"]["type"], "Feature")
        self.assertEqual(r["ruta_geojson"]["geometry"], GEOMETRIA)
        self.assertEqual(r["ruta_geojson"]["properties"]["distancia_km"], 223.9)
        self.assertEqual(osrm_ok.llamada, ((-31.2503, -61.4917), (-32.694889, -60.723444)))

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

    def test_cruce_calculado_pero_stop_sin_evaluar(self):
        r = calcular_salida(entrada(), obtener_ruta=osrm_ok)
        self.assertIsNone(r["estado_stop"])
        self.assertTrue(r["motivo_alerta"].startswith("SIN_EVALUAR: falta acordar la regla"))
        # salida 11:14, llegada 14:00: el cruce cae entre ambas y es distinto de la llegada
        cruce = r["hora_cruce_anillo_30km"]
        self.assertIsNotNone(cruce)
        self.assertLess(r["hora_sugerida_salida"], cruce)
        self.assertLess(cruce, r["rango_llegada"]["desde"])

    def test_sin_ruta_no_hay_cruce(self):
        r = calcular_salida(entrada(origen="Pueblo desconocido", tiempo_viaje_min_opcional=90),
                            obtener_ruta=osrm_ok)
        self.assertIsNone(r["hora_cruce_anillo_30km"])
        self.assertIn("falta la hora de cruce", r["motivo_alerta"])


if __name__ == "__main__":
    unittest.main()

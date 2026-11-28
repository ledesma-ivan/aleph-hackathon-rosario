import unittest

from rol_b.anillo import distancia_km, fraccion_entrada_anillo

CENTRO = (-60.723444, -32.694889)  # muelle COFCO PGSM (lon, lat)


class TestAnillo(unittest.TestCase):
    def test_primera_entrada_entre_dos_vertices_exteriores(self):
        centro = (0.0, 0.0)
        oeste, este = (-0.4, 0.0), (0.4, 0.0)
        longitud = distancia_km(oeste, este) + distancia_km(este, centro)
        esperado = (distancia_km(oeste, centro) - 30) / longitud
        self.assertAlmostEqual(fraccion_entrada_anillo([oeste, este, centro], centro),
                               esperado, places=7)

    def test_recta_hacia_el_centro_entra_a_30_km(self):
        origen = (CENTRO[0], CENTRO[1] + 0.9)  # ~100 km al norte, mismo meridiano
        total = distancia_km(origen, CENTRO)
        f = fraccion_entrada_anillo([list(origen), list(CENTRO)], CENTRO)
        self.assertAlmostEqual(f, 1 - 30 / total, places=4)

    def test_varios_tramos(self):
        a = (CENTRO[0], CENTRO[1] + 0.9)
        b = (CENTRO[0], CENTRO[1] + 0.45)  # ~50 km, todavía afuera
        total = distancia_km(a, CENTRO)
        f = fraccion_entrada_anillo([list(a), list(b), list(CENTRO)], CENTRO)
        self.assertAlmostEqual(f, 1 - 30 / total, places=4)

    def test_origen_dentro_del_anillo(self):
        cerca = (CENTRO[0], CENTRO[1] + 0.1)  # ~11 km
        self.assertEqual(fraccion_entrada_anillo([list(cerca), list(CENTRO)], CENTRO), 0.0)

    def test_ruta_que_nunca_entra(self):
        lejos = [[-61.5, -31.0], [-61.4, -31.1]]
        self.assertIsNone(fraccion_entrada_anillo(lejos, CENTRO))


if __name__ == "__main__":
    unittest.main()

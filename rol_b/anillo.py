"""Cruce del anillo de 30 km de STOP 5.0.

Acordado con el equipo (2026-11-28): centro = muelle COFCO PGSM; la hora de cruce se estima
según la proporción del recorrido (medido sobre la geometría de la ruta) hasta que la ruta
entra por primera vez al círculo. Supone velocidad uniforme a lo largo del viaje.
"""

from __future__ import annotations

import math

RADIO_TIERRA_KM = 6371.0088
RADIO_ANILLO_KM = 30.0


def distancia_km(a, b) -> float:
    """Distancia haversine entre dos puntos (lon, lat)."""
    lon1, lat1, lon2, lat2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * RADIO_TIERRA_KM * math.asin(math.sqrt(h))


def fraccion_entrada_anillo(coords, centro, radio_km: float = RADIO_ANILLO_KM) -> float | None:
    """Fracción (0..1) del recorrido en la que la ruta entra al círculo; None si nunca entra.

    coords: lista de [lon, lat] (GeoJSON LineString). centro: (lon, lat).
    """
    if len(coords) < 2:
        return None
    tramos = [distancia_km(coords[i], coords[i + 1]) for i in range(len(coords) - 1)]
    total = sum(tramos)
    if total == 0:
        return None
    if distancia_km(coords[0], centro) <= radio_km:
        return 0.0  # el origen ya está dentro del anillo
    recorrido = 0.0
    for (a, b), largo in zip(zip(coords, coords[1:]), tramos):
        def distancia_en(fraccion):
            return distancia_km((a[0] + (b[0] - a[0]) * fraccion,
                                 a[1] + (b[1] - a[1]) * fraccion), centro)

        adentro = 1.0
        distancia_final = distancia_km(b, centro)
        if distancia_final > radio_km:
            # Buscar el punto más próximo solo si el tramo puede alcanzar el anillo.
            if distancia_final - largo > radio_km:
                recorrido += largo
                continue
            izquierda, derecha = 0.0, 1.0
            for _ in range(50):
                tercio = (derecha - izquierda) / 3
                p, q = izquierda + tercio, derecha - tercio
                if distancia_en(p) <= distancia_en(q):
                    derecha = q
                else:
                    izquierda = p
            adentro = (izquierda + derecha) / 2
        if distancia_en(adentro) <= radio_km:
            afuera = 0.0
            for _ in range(40):
                medio = (afuera + adentro) / 2
                if distancia_en(medio) <= radio_km:
                    adentro = medio
                else:
                    afuera = medio
            return (recorrido + largo * adentro) / total
        recorrido += largo
    return None

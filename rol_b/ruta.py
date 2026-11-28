"""Catálogo de terminales, resolución de origen y ruta OSRM (mismo servicio que usa reportes.py)."""

from __future__ import annotations

import json
from urllib.error import URLError
from urllib.request import urlopen

# Catálogo compartido. COFCO_PGSM acordado con Rol C; coordenadas del muelle tomadas de reportes.py.
TERMINALES = {
    "COFCO_PGSM": {"nombre": "Muelle COFCO PGSM", "lat": -32.694889, "lon": -60.723444},
}

# Orígenes por nombre que no requieren geocodificación (centro de Rafaela, igual que reportes.py).
ORIGENES_CONOCIDOS = {
    "rafaela": (-31.2503, -61.4917),
}

OSRM_URL = "https://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}"


class RutaNoDisponible(Exception):
    """OSRM no respondió o no encontró recorrido."""


def coordenadas_terminal(terminal) -> tuple[float, float]:
    datos = TERMINALES.get(terminal)
    if datos is None:
        raise ValueError(f"terminal: {terminal!r} no está en el catálogo ({', '.join(TERMINALES)})")
    return datos["lat"], datos["lon"]


def resolver_origen(origen) -> tuple[float, float] | None:
    """Devuelve (lat, lon) o None si el origen es un nombre sin coordenadas conocidas."""
    if isinstance(origen, (list, tuple)):
        if len(origen) != 2 or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in origen):
            raise ValueError(f"origen: se espera [lat, lon], llegó {origen!r}")
        lat, lon = float(origen[0]), float(origen[1])
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError(f"origen: coordenadas fuera de rango {origen!r} (orden [lat, lon])")
        return lat, lon
    if isinstance(origen, str):
        return ORIGENES_CONOCIDOS.get(origen.strip().casefold())
    raise ValueError(f"origen: se espera nombre o [lat, lon], llegó {origen!r}")


def obtener_ruta_osrm(origen: tuple[float, float], destino: tuple[float, float], timeout: float = 20) -> dict:
    url = OSRM_URL.format(lat1=origen[0], lon1=origen[1], lat2=destino[0], lon2=destino[1])
    url += "?overview=full&geometries=geojson&steps=true"
    try:
        with urlopen(url, timeout=timeout) as respuesta:
            datos = json.load(respuesta)
    except (URLError, TimeoutError, ValueError) as error:
        raise RutaNoDisponible("OSRM no respondió con una ruta válida") from error
    if not datos.get("routes"):
        raise RutaNoDisponible("OSRM no encontró recorrido")
    ruta = datos["routes"][0]
    return {"duracion_s": ruta["duration"], "distancia_m": ruta["distance"],
            "geometria": ruta["geometry"], "legs": ruta["legs"]}

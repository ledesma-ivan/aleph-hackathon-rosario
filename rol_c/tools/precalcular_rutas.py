"""Calcula una vez la ruta de cada localidad a COFCO con el motor (rol B) y la guarda para el mapa.

Uso, con el motor prendido en el puerto 8001:  python -m tools.precalcular_rutas
"""
import json
import time
from datetime import datetime
from pathlib import Path

import httpx

from bot.catalogo import LOCALIDADES

MOTOR = "http://127.0.0.1:8001/salida"
DESTINO = Path(__file__).resolve().parent.parent / "mapa" / "static" / "rutas.json"


def calcular(punto):
    r = httpx.post(MOTOR, timeout=40, json={
        "origen": list(punto), "terminal": "COFCO_PGSM",
        "turno_inicio": "2026-11-28T14:00:00-03:00", "turno_fin": "2026-11-28T16:00:00-03:00",
        "margen_demora_min": 30})
    r.raise_for_status()
    d = r.json()
    salida, cruce = (datetime.fromisoformat(d[k])
                     for k in ("hora_sugerida_salida", "hora_cruce_anillo_30km"))
    coords = d["ruta_geojson"]["geometry"]["coordinates"]
    paso = max(1, len(coords) // 400)  # alcanza para dibujar
    return {"punto": list(punto),
            "km": d["ruta_geojson"]["properties"]["distancia_km"],
            "min": d["tiempo_viaje_min"],
            "min_hasta_anillo": round((cruce - salida).total_seconds() / 60),
            "linea": coords[:-1:paso] + coords[-1:]}


def main():
    rutas = {}
    for boton, punto in LOCALIDADES.items():
        nombre = boton.split(" ", 1)[1]
        rutas[nombre] = calcular(punto)
        x = rutas[nombre]
        print(f"{nombre}: {x['km']} km, {x['min']} min, anillo a los {x['min_hasta_anillo']} min")
        time.sleep(1.2)  # límite del servidor público de OSRM
    DESTINO.write_text(json.dumps(rutas, ensure_ascii=False), encoding="utf-8")
    print("guardado en", DESTINO)


if __name__ == "__main__":
    main()

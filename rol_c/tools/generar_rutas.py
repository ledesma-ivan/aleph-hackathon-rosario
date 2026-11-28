"""Calcula UNA vez las rutas de ejemplo con OSRM público y arma seed/motor_*.json.
La ruta 'segura' (desvío por un punto intermedio) y los niveles de riesgo son ILUSTRATIVOS."""
import json, time
from pathlib import Path
import httpx

SEED = Path(__file__).resolve().parent.parent / "seed"
ORIGEN = (-33.044, -61.168)  # Casilda
# terminal: (punto intermedio de la ruta segura, estado, score segura, score directa)
CASOS = {
    "COFCO_PGSM": ((-32.86, -60.88), "EN_VENTANA", 22, 78),
    "UNIDAD_6": ((-33.04, -60.75), "MUY_TEMPRANO_MULTA", 30, 71),
    "RENOVA_TIMBUES": ((-32.78, -60.93), "TARDE_FUERA_TURNO", 28, 66),
}
PARADA = {"nombre": "Parada de ejemplo RN 33", "lat": -33.01, "lon": -60.95,
          "direccion": "RN 33 (ubicación aproximada)", "seguridad": "simulada"}

def ruta(puntos):
    coords = ";".join(f"{lon},{lat}" for lat, lon in puntos)
    r = httpx.get(f"https://router.project-osrm.org/route/v1/driving/{coords}",
                  params={"overview": "simplified", "geometries": "geojson"}, timeout=30)
    r.raise_for_status()
    time.sleep(1.2)  # límite del servidor público
    d = r.json()["routes"][0]
    return d["geometry"]["coordinates"], round(d["duration"] / 60 * 1.3), d["distance"] / 1000

def geojson(coords, niveles):
    """Parte la línea en tramos, uno por nivel."""
    n, k = len(coords) - 1, len(niveles)
    feats = [{"type": "Feature", "properties": {"nivel": niv},
              "geometry": {"type": "LineString",
                           "coordinates": coords[i * n // k:(i + 1) * n // k + 1]}}
             for i, niv in enumerate(niveles)]
    return {"type": "FeatureCollection", "features": feats}

term = json.loads((SEED / "terminales.json").read_text(encoding="utf-8"))
for cod, (via, estado, s_seg, s_dir) in CASOS.items():
    fin = (term[cod]["lat"], term[cod]["lon"])
    cd, td, kd = ruta([ORIGEN, fin])
    cs, ts, ks = ruta([ORIGEN, via, fin])
    medio = cd[len(cd) * 2 // 3]
    sig = cd[min(len(cd) * 2 // 3 + 3, len(cd) - 1)]
    plan = {
        "tiempo_viaje_min": ts, "hora_sugerida_salida": None, "hora_cruce_anillo_30km": None,
        "rango_llegada": None, "estado_stop": estado, "riesgo_boquilleo": "BAJO",
        "riesgo_score": s_seg,
        "motivo_alerta": "Si pasás de noche por Circunvalación, no frenes en los accesos",
        "parada_segura": PARADA,
        "rutas": {
            "directa": {"tiempo_min": td, "riesgo_score": s_dir, "riesgo": "ALTO",
                        "ruta_geojson": geojson(cd, ["bajo", "medio", "alto"])},
            "segura": {"tiempo_min": ts, "riesgo_score": s_seg, "riesgo": "BAJO",
                       "ruta_geojson": geojson(cs, ["bajo", "bajo", "medio"])},
        },
        "tramos_riesgo": [{"desde": [medio[1], medio[0]], "hasta": [sig[1], sig[0]],
                           "nivel": "ALTO", "motivo": "Ejemplo: frenado obligado y poca luz"}],
    }
    (SEED / f"motor_{cod}.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    print(f"{cod}: directa {td} min {kd:.0f} km | segura {ts} min {ks:.0f} km")

REP = [(-32.987, -60.687, "boquilleo"), (-32.955, -60.705, "boquilleo"), (-32.93, -60.71, "piedras"),
       (-32.80, -60.80, "boquilleo"), (-32.735, -60.74, "seguimiento"), (-32.68, -60.78, "otro")]
(SEED / "reportes_seed.json").write_text(json.dumps(
    [{"id": i, "lat": a, "lon": o, "tipo": t, "origen": "seed", "verificado": False,
      "ts": f"2026-11-27T{15 + i}:10:00-03:00"} for i, (a, o, t) in enumerate(REP, 1)]), encoding="utf-8")

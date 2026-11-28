"""Selección de lugares candidatos; ninguno se presenta como seguro verificado."""
import json
import math
from datetime import datetime
from pathlib import Path

CATALOGO = Path(__file__).resolve().parents[1] / "seed" / "paradas_candidatas.json"


def _distancia_km(a_lat, a_lon, b_lat, b_lon):
    radio = 6371
    p1, p2 = math.radians(a_lat), math.radians(b_lat)
    dp, dl = p2 - p1, math.radians(b_lon - a_lon)
    x = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * radio * math.asin(math.sqrt(x))


def seleccionar_parada(plan: dict, terminal: str) -> dict | None:
    if plan.get("estado_stop") != "MUY_TEMPRANO_MULTA":
        return None
    cruce = plan.get("hora_cruce_anillo_30km")
    turno = plan.get("turno_inicio")
    if not cruce or not turno:
        return None
    try:
        objetivo = datetime.fromisoformat(turno)  # entrada 2 h antes del turno
        objetivo = objetivo.replace(hour=objetivo.hour)  # conservar tz explícita
        limite = objetivo.timestamp() - 2 * 3600
        desde = datetime.fromisoformat(cruce).timestamp()
        espera_min = max(0, round((limite - desde) / 60))
        candidatos = json.loads(CATALOGO.read_text(encoding="utf-8"))
    except (ValueError, OSError, TypeError):
        return None
    if not candidatos:
        return None
    parada = candidatos[0].copy()
    terminal_data = {"COFCO_PGSM": (-32.694889, -60.723444),
                     "RENOVA_TIMBUES": (-32.67, -60.77),
                     "UNIDAD_6": (-32.98, -60.63)}.get(terminal)
    if terminal_data:
        parada["distancia_km_al_puerto"] = round(_distancia_km(
            parada["lat"], parada["lon"], *terminal_data))
    parada["espera_min"] = espera_min
    parada["hora_objetivo"] = datetime.fromtimestamp(limite, tz=objetivo.tzinfo).strftime("%H:%M")
    return parada

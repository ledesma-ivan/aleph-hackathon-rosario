"""Incidentes publicados usados por el mapa, con ubicación y precisión declaradas."""
import csv
from pathlib import Path

CSV_PATH = Path(__file__).resolve().parents[2] / "data" / "incidentes.csv"
# Coordenadas representativas, no puntos verificados del hecho.
COORDENADAS_REFERENCIA = {
    "AND-20260829-01": (-32.66, -60.86),
    "ROS-20231030-01": (-32.99, -60.67),
}
DESCRIPCIONES = {
    "AND-20260829-01": "5.360 kg de cereal robados en tránsito; boquilleo nocturno",
    "ROS-20231030-01": "Ataque de boquilleros denunciado en Circunvalación y Uriburu",
}


def cargar_incidentes(path: Path = CSV_PATH) -> list[dict]:
    try:
        with path.open(encoding="utf-8-sig", newline="") as archivo:
            filas = list(csv.DictReader(archivo))
    except OSError:
        return []
    incidentes = []
    for fila in filas:
        coords = COORDENADAS_REFERENCIA.get(fila.get("id"))
        if not coords or not fila.get("fuente_url"):
            continue
        incidentes.append({**fila, "descripcion": DESCRIPCIONES.get(fila.get("id"), "Incidente publicado"),
                           "lat": coords[0], "lon": coords[1],
                           "precision_geografica": fila.get("precision_geografica") or "sin_datos",
                           "estado": "publicado", "coordenada_es_referencia": True})
    return incidentes


def resumen_kpis(reportes: list[dict], incidentes: list[dict]) -> dict:
    alertas = sum(1 for reporte in reportes if reporte.get("origen") in {"telegram", "jurado"}
                  or str(reporte.get("origen", "")).startswith("telegram:"))
    # No hay telemetría de camiones ni registro de toneladas efectivamente protegidas.
    kilos_documentados = sum(int(i["faltante_kg"]) for i in incidentes if i.get("faltante_kg"))
    return {"camiones_activos": None, "alertas_en_vivo": alertas,
            "toneladas_protegidas": None, "kilos_en_incidentes_documentados": kilos_documentados}

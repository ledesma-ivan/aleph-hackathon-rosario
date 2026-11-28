"""Rol B - Hora de salida (primera integración, tiempo de viaje manual).

Entrada (dict, nombres del contrato con Front):
    origen                     str | [lat, lon]   (no se usa todavía)
    terminal                   str  ID del catálogo compartido (no se usa todavía)
    turno_inicio, turno_fin    ISO 8601 con zona horaria, p. ej. "2026-11-28T14:00:00-03:00"
    margen_demora_min          int >= 0
    hora_salida_probada        null | ISO 8601 con zona horaria
    tiempo_viaje_min_opcional  int > 0 (obligatorio en esta entrega, no hay OSRM aún)

Supuestos (PENDIENTES DE CONFIRMAR con Rol C):
    - Llegada = salida + tiempo de viaje. Rango de llegada = [llegada, llegada + margen].
    - Hora sugerida = turno_inicio - tiempo de viaje (llega justo al abrir la franja,
      así la demora máxima tiene toda la ventana para absorberse).
    - rango_llegada corresponde a hora_salida_probada si viene; si no, a la sugerida.
    - estado_stop se emite solo si viene hora_salida_probada; si no, va null y
      motivo_alerta empieza con "SIN_EVALUAR".
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta

EN_VENTANA = "EN_VENTANA"
MUY_TEMPRANO_MULTA = "MUY_TEMPRANO_MULTA"
TARDE_FUERA_TURNO = "TARDE_FUERA_TURNO"
SIN_EVALUAR = "SIN_EVALUAR"  # va en motivo_alerta, NO en estado_stop (pendiente de acordar)


def _parse_dt(valor, campo: str) -> datetime:
    if not isinstance(valor, str):
        raise ValueError(f"{campo}: se espera fecha y hora ISO 8601 en texto, llegó {valor!r}")
    try:
        dt = datetime.fromisoformat(valor)
    except ValueError as e:
        raise ValueError(f"{campo}: formato inválido {valor!r} (usar 2026-11-28T14:00:00-03:00)") from e
    if dt.tzinfo is None:
        raise ValueError(f"{campo}: falta la zona horaria en {valor!r} (p. ej. -03:00)")
    return dt


def _parse_min(valor, campo: str, minimo: int) -> int:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or valor < minimo:
        raise ValueError(f"{campo}: se espera un número >= {minimo}, llegó {valor!r}")
    return int(round(valor))


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


def _evaluar(desde: datetime, hasta: datetime, inicio: datetime, fin: datetime):
    if desde < inicio:
        return MUY_TEMPRANO_MULTA, f"Llega {_iso(desde)}, antes del inicio del turno {_iso(inicio)}"
    if desde > fin:
        return TARDE_FUERA_TURNO, f"Llega {_iso(desde)}, después del fin del turno {_iso(fin)}"
    if hasta > fin:
        return TARDE_FUERA_TURNO, (
            f"Con la demora máxima llegaría {_iso(hasta)}, después del fin del turno {_iso(fin)}"
        )
    return EN_VENTANA, None


def calcular_salida(entrada: dict) -> dict:
    inicio = _parse_dt(entrada.get("turno_inicio"), "turno_inicio")
    fin = _parse_dt(entrada.get("turno_fin"), "turno_fin")
    if fin <= inicio:
        raise ValueError(
            "turno_fin debe ser posterior a turno_inicio "
            "(si cruza medianoche, turno_fin lleva la fecha del día siguiente)"
        )
    margen = _parse_min(entrada.get("margen_demora_min", 0), "margen_demora_min", 0)
    if entrada.get("tiempo_viaje_min_opcional") is None:
        raise ValueError("tiempo_viaje_min_opcional es obligatorio en esta entrega (todavía no hay OSRM)")
    viaje = _parse_min(entrada["tiempo_viaje_min_opcional"], "tiempo_viaje_min_opcional", 1)

    probada_raw = entrada.get("hora_salida_probada")
    probada = None if probada_raw is None else _parse_dt(probada_raw, "hora_salida_probada")

    t_viaje = timedelta(minutes=viaje)
    t_margen = timedelta(minutes=margen)
    sugerida = inicio - t_viaje

    alertas = []
    ventana_min = int((fin - inicio).total_seconds() // 60)
    if margen > ventana_min:
        alertas.append(
            f"El margen de demora ({margen} min) supera la ventana del turno ({ventana_min} min): "
            "el rango completo de llegada no entra en la franja"
        )

    salida_eval = probada if probada is not None else sugerida
    desde = salida_eval + t_viaje
    hasta = desde + t_margen

    if probada is None:
        estado = None
        alertas.insert(0, f"{SIN_EVALUAR}: no se indicó hora_salida_probada")
    else:
        estado, motivo = _evaluar(desde, hasta, inicio, fin)
        if motivo:
            alertas.insert(0, motivo)

    return {
        "tiempo_viaje_min": viaje,
        "hora_sugerida_salida": _iso(sugerida),
        "hora_cruce_anillo_30km": None,  # después de la integración (falta acordar centro/geometría)
        "rango_llegada": {"desde": _iso(desde), "hasta": _iso(hasta)},
        "estado_stop": estado,
        "motivo_alerta": " | ".join(alertas) if alertas else None,
        "parada_segura": None,  # después de la integración
        "ruta_geojson": None,  # después de la integración (OSRM)
        "riesgo_boquilleo": None,  # Rol A
        "puntos_riesgo_ruta": None,  # Rol A
    }


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Uso: python -m rol_b entrada.json", file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as f:
        entrada = json.load(f)
    try:
        salida = calcular_salida(entrada)
    except ValueError as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps(salida, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

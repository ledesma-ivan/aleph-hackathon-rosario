"""Rol B - Hora de salida.

Entrada (dict, nombres del contrato con Front):
    origen                     str | [lat, lon]   nombre conocido (p. ej. "Rafaela") o coordenadas
    terminal                   str  ID del catálogo compartido (rol_b.ruta.TERMINALES)
    turno_inicio, turno_fin    ISO 8601 con zona horaria, p. ej. "2026-11-28T14:00:00-03:00"
    margen_demora_min          int >= 0
    hora_salida_probada        null | ISO 8601 con zona horaria
    tiempo_viaje_min_opcional  null | int > 0. Si viene, tiene prioridad sobre OSRM y sirve de
                               respaldo si OSRM falla. Si no viene, el tiempo sale de OSRM.

Ruta: si el origen tiene coordenadas, se pide la ruta a OSRM (perfil automóvil del servidor
público; un camión puede tardar más) y se devuelve en ruta_geojson como Feature LineString.

Reglas acordadas con el equipo (2026-11-28):
    - Llegada = salida + tiempo de viaje. Rango de llegada = [llegada, llegada + margen].
    - Hora sugerida = turno_inicio - tiempo de viaje (llega justo al abrir la franja,
      así la demora máxima tiene toda la ventana para absorberse).
    - rango_llegada y hora_cruce_anillo_30km corresponden a hora_salida_probada si viene;
      si no, a la sugerida.
    - Cruce del anillo: ver rol_b/anillo.py (centro en el muelle COFCO PGSM, radio 30 km).
    - estado_stop: ver la regla STOP más abajo; queda en null si no hay hora de cruce.
    - El bot reemplaza el texto "antes del inicio del turno" de motivo_alerta por su propio
      aviso de espera (rol_c/bot/clientes.py): si se cambia esa frase, avisar a Rol C.
"""

from __future__ import annotations

import json
import math
from evidencia import cruce_geografico
import sys
from datetime import datetime, timedelta

from .anillo import fraccion_entrada_anillo
from .ruta import RutaNoDisponible, coordenadas_terminal, obtener_ruta_osrm, resolver_origen

SIN_EVALUAR = "SIN_EVALUAR"  # va en motivo_alerta, NO en estado_stop

# Regla STOP acordada con el equipo (2026-11-28):
#   MUY_TEMPRANO_MULTA  cruza el anillo más de 2 h antes de turno_inicio
#   TARDE_FUERA_TURNO   llega a la terminal después de turno_fin, contando la demora máxima
#   EN_VENTANA          cualquier otro caso
# Sin hora de cruce, estado_stop queda en null.
EN_VENTANA = "EN_VENTANA"
MUY_TEMPRANO_MULTA = "MUY_TEMPRANO_MULTA"
TARDE_FUERA_TURNO = "TARDE_FUERA_TURNO"
ANTICIPACION_MAX_ANILLO = timedelta(hours=2)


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


def _alerta_llegada(desde: datetime, hasta: datetime, inicio: datetime, fin: datetime):
    if desde < inicio:
        return f"Llega {_iso(desde)}, antes del inicio del turno {_iso(inicio)}"
    if desde > fin:
        return f"Llega {_iso(desde)}, después del fin del turno {_iso(fin)}"
    if hasta > fin:
        return f"Con la demora máxima llegaría {_iso(hasta)}, después del fin del turno {_iso(fin)}"
    return None


def _feature_ruta(ruta: dict) -> dict:
    return {
        "type": "Feature",
        "geometry": ruta["geometria"],
        "properties": {
            "fuente": "OSRM",
            "perfil": "automóvil",
            "distancia_km": round(ruta["distancia_m"] / 1000, 1),
            "duracion_min": math.ceil(ruta["duracion_s"] / 60),
        },
    }


def calcular_salida(entrada: dict, obtener_ruta=obtener_ruta_osrm) -> dict:
    inicio = _parse_dt(entrada.get("turno_inicio"), "turno_inicio")
    fin = _parse_dt(entrada.get("turno_fin"), "turno_fin")
    if fin <= inicio:
        raise ValueError(
            "turno_fin debe ser posterior a turno_inicio "
            "(si cruza medianoche, turno_fin lleva la fecha del día siguiente)"
        )
    margen = _parse_min(entrada.get("margen_demora_min", 0), "margen_demora_min", 0)
    manual_raw = entrada.get("tiempo_viaje_min_opcional")
    manual = None if manual_raw is None else _parse_min(manual_raw, "tiempo_viaje_min_opcional", 1)

    probada_raw = entrada.get("hora_salida_probada")
    probada = None if probada_raw is None else _parse_dt(probada_raw, "hora_salida_probada")

    destino = coordenadas_terminal(entrada.get("terminal"))
    origen = resolver_origen(entrada.get("origen"))
    ruta = None
    avisos_ruta = []
    if origen is None:
        if manual is None:
            raise ValueError(
                f"origen: {entrada.get('origen')!r} no tiene coordenadas conocidas; "
                "enviar [lat, lon] o tiempo_viaje_min_opcional"
            )
        avisos_ruta.append("Ruta no calculada: el origen no tiene coordenadas; se usa el tiempo manual")
    else:
        try:
            ruta = obtener_ruta(origen, destino)
        except RutaNoDisponible as error:
            if manual is None:
                raise
            avisos_ruta.append(f"Ruta no disponible ({error}); se usa el tiempo manual")
    # Segundos enteros (al más cercano): los horarios se muestran sin fracción, y así probar la
    # hora sugerida da llegada exacta a turno_inicio en vez de un segundo antes.
    segundos_viaje = manual * 60 if manual is not None else round(ruta["duracion_s"])
    t_viaje = timedelta(seconds=segundos_viaje)
    t_margen = timedelta(minutes=margen)
    sugerida = inicio - t_viaje

    salida_eval = probada if probada is not None else sugerida
    desde = salida_eval + t_viaje
    hasta = desde + t_margen

    # Cruce del anillo: misma salida que rango_llegada, proporción del recorrido sobre la geometría.
    cruce = None
    if ruta is not None:
        centro = (destino[1], destino[0])  # (lon, lat) del muelle
        fraccion = fraccion_entrada_anillo(ruta["geometria"]["coordinates"], centro)
        if fraccion is not None:
            cruce = salida_eval + t_viaje * fraccion

    estado = None
    if cruce is None:
        alertas = [f"{SIN_EVALUAR}: falta la hora de cruce del anillo de 30 km"]
    elif cruce < inicio - ANTICIPACION_MAX_ANILLO:
        estado = MUY_TEMPRANO_MULTA
        alertas = [
            f"Cruza el anillo de 30 km a las {_iso(cruce)}, más de 2 h antes del turno "
            f"(no antes de {_iso(inicio - ANTICIPACION_MAX_ANILLO)})"
        ]
    elif hasta > fin:
        estado = TARDE_FUERA_TURNO
        alertas = []  # el motivo lo agrega _alerta_llegada o el aviso de margen
    else:
        estado = EN_VENTANA
        alertas = []
    ventana_min = int((fin - inicio).total_seconds() // 60)
    if margen > ventana_min:
        alertas.append(
            f"El margen de demora ({margen} min) supera la ventana del turno ({ventana_min} min): "
            "el rango completo de llegada no entra en la franja"
        )

    if probada is None:
        alertas.append("No se indicó hora_salida_probada")
    else:
        motivo = _alerta_llegada(desde, hasta, inicio, fin)
        if motivo:
            alertas.append(motivo)
    alertas.extend(avisos_ruta)
    evidencia = cruce_geografico({"geometry": ruta["geometria"], "legs": ruta.get("legs", [{"steps": []}])}) if ruta else None

    return {
        "tiempo_viaje_min": math.ceil(segundos_viaje / 60),
        "hora_sugerida_salida": _iso(sugerida),
        "hora_cruce_anillo_30km": _iso(cruce) if cruce else None,
        "rango_llegada": {"desde": _iso(desde), "hasta": _iso(hasta)},
        "estado_stop": estado,
        "motivo_alerta": " | ".join(alertas) or None,
        "parada_segura": None,  # después de la integración
        "ruta_geojson": _feature_ruta(ruta) if ruta else None,
        "riesgo_boquilleo": evidencia["estado"] if evidencia else "SIN_DATOS",
        "puntos_riesgo_ruta": (evidencia["antecedentes_locales"] + evidencia["tramos_criticos"]) if evidencia else [],
    }


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Uso: python -m rol_b entrada.json", file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as f:
        entrada = json.load(f)
    try:
        salida = calcular_salida(entrada)
    except (ValueError, RutaNoDisponible) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps(salida, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

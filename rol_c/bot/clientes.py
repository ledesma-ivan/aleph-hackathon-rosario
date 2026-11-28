"""Motor (rol B), API de reportes (rol A) y mapa local, con timeout y plan B."""
import json
import logging
import os
import re
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from pathlib import Path

import httpx

from .catalogo import hhmm

log = logging.getLogger(__name__)
SEED = Path(__file__).resolve().parent.parent / "seed"
TIMEOUT = httpx.Timeout(3.0)
TIMEOUT_MOTOR = httpx.Timeout(25.0)  # el motor consulta OSRM (hasta 20 s)
MINUTOS_ANILLO_A_TERMINAL = 40  # solo para los datos de ejemplo


class MotorNoDisponible(Exception):
    """El cálculo real falló: se avisa al chofer, no se reemplaza por un ejemplo."""


def _modo_demo() -> bool:
    return os.getenv("MODO_DEMO", "1") == "1"


def _url(nombre: str, defecto: str) -> str:
    return os.getenv(nombre, defecto).rstrip("/")


def _mock_motor(terminal: str, turno_ini: str, turno_fin: str, hora_probada: str | None) -> dict:
    """Datos de ejemplo con horarios coherentes con el turno elegido."""
    plan = json.loads((SEED / f"motor_{terminal}.json").read_text(encoding="utf-8"))
    ini, fin = datetime.fromisoformat(turno_ini), datetime.fromisoformat(turno_fin)
    viaje = timedelta(minutes=plan["tiempo_viaje_min"])
    anillo = timedelta(minutes=MINUTOS_ANILLO_A_TERMINAL)
    if hora_probada:
        salida = datetime.fromisoformat(hora_probada)
    else:  # cada terminal muestra un estado distinto
        salida = {"EN_VENTANA": ini - viaje - timedelta(minutes=10),
                  "MUY_TEMPRANO_MULTA": ini - timedelta(hours=2, minutes=30) - viaje + anillo,
                  "TARDE_FUERA_TURNO": fin - viaje + timedelta(minutes=30)}[plan["estado_stop"]]
    llegada = salida + viaje
    cruce = llegada - anillo
    limite = ini - timedelta(hours=2)
    if cruce < limite:
        estado, motivo = "MUY_TEMPRANO_MULTA", f"Muy temprano: esperá en la parada hasta {limite:%H:%M}"
    elif llegada > fin:
        estado, motivo = "TARDE_FUERA_TURNO", "Fuera de turno: reprogramá en STOP"
    else:
        estado, motivo = "EN_VENTANA", plan["motivo_alerta"]
    plan.update(
        es_ejemplo=True,
        estado_stop=estado, motivo_alerta=motivo,
        hora_sugerida_salida=salida.isoformat(), hora_cruce_anillo_30km=cruce.isoformat(),
        rango_llegada={"desde": (llegada - timedelta(minutes=10)).isoformat(),
                       "hasta": (llegada + timedelta(minutes=10)).isoformat()})
    return plan


async def _post(url: str, **kwargs) -> bool:
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as c:
            (await c.post(url, **kwargs)).raise_for_status()
        return True
    except Exception as e:
        log.warning("No pude enviar a %s: %s", url, e)
        return False


def _motor_real(terminal: str) -> bool:
    # Rol B hoy solo calcula COFCO PGSM; las otras terminales usan datos de ejemplo
    return os.getenv("MOTOR_REAL", "0") == "1" and terminal == "COFCO_PGSM"


def _aclarar_espera(plan: dict, turno_ini: str) -> str | None:
    """Con el anillo permitido, llegar antes del turno es esperar, no una falta."""
    motivo = plan.get("motivo_alerta")
    llegada = (plan.get("rango_llegada") or {}).get("desde")
    if plan.get("estado_stop") != "EN_VENTANA" or not motivo or not llegada:
        return motivo
    partes = [m for m in motivo.split(" | ") if "antes del inicio del turno" not in m]
    espera = datetime.fromisoformat(turno_ini) - datetime.fromisoformat(llegada)
    if espera >= timedelta(minutes=1):
        partes.append(f"Llegás {int(espera.total_seconds() // 60)} min antes de que abra tu turno: "
                      "vas a tener que esperar (el cruce del anillo está permitido)")
    return " | ".join(partes) or None


def _legible(motivo: str | None) -> str | None:
    """Saca los códigos internos y deja las horas como HH:MM."""
    if not motivo:
        return None
    partes = [m for m in motivo.split(" | ") if not m.startswith(("SIN_EVALUAR", "No se indic"))]
    texto = re.sub(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d", lambda m: hhmm(m[0]), ". ".join(partes))
    return texto or None


async def _pedir_salida(lat, lon, terminal, turno_ini, turno_fin, margen, hora_probada) -> dict:
    payload = {"origen": [lat, lon], "terminal": terminal,
               "turno_inicio": turno_ini, "turno_fin": turno_fin,
               "margen_demora_min": margen, "hora_salida_probada": hora_probada,
               "tiempo_viaje_min_opcional": None}  # el motor lo calcula con OSRM
    url = f"{_url('MOTOR_URL', 'http://127.0.0.1:8001')}/salida"
    async with httpx.AsyncClient(timeout=TIMEOUT_MOTOR) as c:
        r = await c.post(url, json=payload)
        r.raise_for_status()
        plan = r.json()
        if hora_probada is None and plan.get("estado_stop") is None:
            # sin hora probada no hay color: preguntamos de nuevo con la sugerida
            payload["hora_salida_probada"] = plan["hora_sugerida_salida"]
            r = await c.post(url, json=payload)
            r.raise_for_status()
            plan = r.json()
    plan["motivo_alerta"] = _legible(_aclarar_espera(plan, turno_ini))
    # lo que el motor no devuelve (parada, riesgo) queda vacío: no se completa con ejemplos
    plan["rutas"] = plan.get("rutas") or {}
    return plan


async def consultar_motor(lat, lon, terminal, turno_ini, turno_fin,
                          margen=30, hora_probada=None) -> dict:
    if _motor_real(terminal):
        try:
            return await _pedir_salida(lat, lon, terminal, turno_ini, turno_fin,
                                       margen, hora_probada)
        except Exception as e:  # timeout, 422, JSON roto…
            log.warning("Motor caído: %s", e)
            raise MotorNoDisponible from e
    return _mock_motor(terminal, turno_ini, turno_fin, hora_probada)


def consultar_motor_demo(terminal: str, turno_ini: str, turno_fin: str,
                         hora_probada: str) -> dict:
    """Plan local determinista para los botones de escenario; no llama servicios externos."""
    plan = _mock_motor(terminal, turno_ini, turno_fin, hora_probada)
    plan["procedencia_datos"] = "demo_local"
    plan["clima"] = "SIN_DATOS"
    return plan


async def avisar_terminal(terminal: str, plan: dict | None) -> str:
    """Le dice al mapa qué consulta mostrar (o que falló) y devuelve su código."""
    hora = datetime.now(timezone(timedelta(hours=-3))).strftime("%H:%M:%S")
    consulta = f"{hora} · {uuid4().hex[:8]}"
    datos = plan or {}
    confirmado = await _post(
        f"{_url('MAPA_URL', 'http://127.0.0.1:8000')}/api/activa", params={"t": terminal},
        json={"consulta": consulta, "fallida": plan is None, "ejemplo": bool(datos.get("es_ejemplo")),
              "ruta": datos.get("ruta_geojson"), "salida": datos.get("hora_sugerida_salida"),
              "cruce": datos.get("hora_cruce_anillo_30km"), "llegada": datos.get("rango_llegada"),
              "evidencia": datos.get("puntos_riesgo_ruta", []),
              "riesgo_boquilleo": datos.get("riesgo_boquilleo", "SIN_DATOS"),
              "estado_stop": datos.get("estado_stop"),
              "turno_inicio": datos.get("turno_inicio"),
              "desde": datos.get("desde"), "estado": datos.get("estado_stop"),
              "salida_pasada": bool(datos.get("salida_pasada")),
              "procedencia_datos": datos.get("procedencia_datos", "motor_real")})
    aviso = f"Consulta {consulta}"
    return aviso if confirmado else aviso + " · El mapa no confirmó la actualización."


async def enviar_reporte(lat, lon, tipo, user_id, origen="telegram", evento_id=None) -> bool:
    """Envía el reporte autenticado al backend SQLite; True solo si fue recibido."""
    token = os.getenv("BOT_TOKEN_INTERNO", "")
    if not token:
        log.warning("No pude enviar el reporte: falta BOT_TOKEN_INTERNO")
        return False
    payload = {"evento_id": str(evento_id or uuid4()), "lat": lat, "lon": lon,
               "tipo": tipo, "origen": origen, "usuario": str(user_id)}
    return await _post(
        f"{_url('API_URL', 'http://127.0.0.1:8001')}/reportes",
        json=payload, headers={"Authorization": f"Bearer {token}"})


async def enviar_balanza(datos: dict, evento_id: str, user_id: int, ubicacion=None) -> bool:
    token = os.getenv("BOT_TOKEN_INTERNO", "")
    if not token:
        return False
    payload = {"evento_id": evento_id, "kg_carta": datos["kg_carta"],
               "kg_balanza": datos["kg_balanza"], "origen": f"telegram:{user_id}"}
    if ubicacion:
        payload.update(lat=ubicacion[0], lon=ubicacion[1])
    return await _post(f"{_url('API_URL', 'http://127.0.0.1:8001')}/reportes/balanza",
                       json=payload, headers={"Authorization": f"Bearer {token}"})

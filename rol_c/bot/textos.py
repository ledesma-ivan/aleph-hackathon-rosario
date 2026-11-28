"""Todos los textos que ve el chofer y los botones compartidos."""
import os
from datetime import datetime

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup

from .catalogo import ahora, dia_hora, hhmm

NOMBRE = "Copiloto Cosecha"
BTN_NUEVA, BTN_REPORTAR, BTN_PARADA = "🚚 Nueva bajada", "🚨 Reportar ataque", "🅿️ Parada segura"
BTN_UBICACION, BTN_EJEMPLO = "📍 Mi ubicación", "📍 Ejemplo Rafaela"
BTN_CANCELAR, BTN_DEJAR = "❌ Cancelar", "👌 Está bien así"
BTN_DEMO_A, BTN_DEMO_B = "🎬 Caso A · ventana de día", "🌙 Caso B · temprano/noche"
BTN_ULTIMA, BTN_NO_REPORTAR = "📌 Usar la última", "✖️ No reportar"
EJEMPLO = (-31.2503, -61.4917)  # centro de Rafaela

MENU = ReplyKeyboardMarkup(
    # con el motor real no hay parada segura: no se ofrece el botón
    [[BTN_NUEVA], [BTN_REPORTAR] + ([] if os.getenv("MOTOR_REAL") == "1" else [BTN_PARADA]),
     [BTN_DEMO_A, BTN_DEMO_B]],
    resize_keyboard=True, is_persistent=True,
    input_field_placeholder="Elegí con los botones 👇")

SEM = {"EN_VENTANA": "🟢 EN VENTANA",
       "MUY_TEMPRANO_MULTA": "🟡 MUY TEMPRANO (multa)",
       "TARDE_FUERA_TURNO": "🔴 FUERA DE TURNO"}

BIENVENIDA = (f"Hola 👋 Soy {NOMBRE}. Usame *parado*; en ruta no toques el celular.\n"
              "📍 Primero, ¿dónde estás?")
PIDE_TERMINAL = "🏭 ¿A qué terminal bajás?"
BTN_HOY, BTN_MANANA = "📅 Hoy", "📅 Mañana"
PIDE_DIA = "📅 ¿Para qué día es tu turno?"
PIDE_TURNO = "🕐 ¿Qué franja te dio STOP?"
CALCULANDO = "⏳ Calculando…"
NO_ENTENDI = "Tocá uno de los botones de abajo 👇"
CANCELADO = "Listo, cancelado. 👇"
SIN_MOTOR = ("⚠️ Motor no disponible: no pude calcular tu viaje.\n"
             "No te muestro datos inventados. Probá de nuevo en un momento.")
EJEMPLO_AVISO = "🧪 DATOS DE EJEMPLO, no son de tu viaje"
SIN_PLAN = "Primero tocá 🚚 Nueva bajada."
SIN_PARADA = "🅿️ Para este viaje todavía no tengo parada segura (SIN DATOS)."
SALIDA_PASADA = "⏰ Ya pasó la hora ideal: este cálculo es saliendo AHORA"
YA_SALIO = "Esa hora ya pasó. Tocá 🚚 Nueva bajada para recalcular."
NO_REPORTADO = "Listo, no envié nada. 👇"
ERROR = "😅 Algo falló, probá de nuevo con /start"


def _riesgo(p: dict, score) -> str:
    """Traduce los códigos internos del motor a palabras para el chofer."""
    valor = p.get('riesgo_boquilleo')
    textos = {'CON_ANTECEDENTES': 'sin calcular (hay robos publicados en la zona)',
              'SIN_DATOS': 'SIN DATOS'}
    return textos.get(valor, valor) if valor else nivel(score)


def nivel(score) -> str:
    if score is None:
        return "SIN DATOS"
    return "BAJO" if score < 34 else ("MEDIO" if score < 67 else "ALTO")


def resumen(p: dict, nombre_terminal: str, ini: str, fin: str) -> str:
    seg = (p.get("rutas") or {}).get("segura", {})
    dur = seg.get("tiempo_min", p.get("tiempo_viaje_min"))
    dur_txt = f"{int(dur) // 60} h {int(dur) % 60:02d}" if isinstance(dur, (int, float)) else "?"
    rl = p.get("rango_llegada") or {}
    score = p.get("riesgo_score", seg.get("riesgo_score"))
    estado = SEM.get(p.get("estado_stop"), "⚪ SIN DATOS")
    anillo = p.get("hora_cruce_anillo_30km")
    cruce = f" → anillo 30 km {hhmm(anillo)} (estimado)" if anillo else ""
    ruta = "Ruta segura" if seg else "Tiempo estimado en auto"
    lineas = [
        f"{estado} · Turno {hhmm(ini)}–{hhmm(fin)} · {nombre_terminal}",
        f"🕐 Salí {dia_hora(p.get('hora_sugerida_salida'))}{cruce} → llegás "
        f"{hhmm(rl.get('desde'))}–{hhmm(rl.get('hasta'))}",
        f"🛡️ {ruta}: {dur_txt} · riesgo {_riesgo(p, score)}",
    ]
    if p.get("salida_pasada"):
        lineas.insert(1, SALIDA_PASADA)
    if p.get("desde"):
        lineas.insert(1, f"📍 Desde {p['desde']}")
    if p.get("es_ejemplo"):
        lineas.insert(0, EJEMPLO_AVISO)
    if p.get("motivo_alerta"):
        lineas.append(f"⚠️ {p['motivo_alerta']}")
    return "\n".join(lineas)


def comparar(p: dict) -> str:
    r = p.get("rutas") or {}
    d, s = r.get("directa", {}), r.get("segura", {})
    if not d and not s:
        return "🛡️ Todavía no tengo rutas para comparar (SIN DATOS)."
    return (f"⚡ Directa: {d.get('tiempo_min', '?')} min · riesgo {d.get('riesgo', '?')}\n"
            f"🛡️ Segura: {s.get('tiempo_min', '?')} min · riesgo {s.get('riesgo', '?')}")


def botones_plan(plan: dict) -> InlineKeyboardMarkup:
    filas = []
    salida = plan.get("hora_sugerida_salida")
    if salida and not plan.get("salida_pasada") and datetime.fromisoformat(salida) > ahora():
        filas.append([InlineKeyboardButton("🔔 Avisame cuándo salir", callback_data="avisar")])
    if plan.get("rutas"):
        filas.append([InlineKeyboardButton("🛣️ Comparar rutas", callback_data="ruta:comparar")])
    return InlineKeyboardMarkup(filas + [
        [InlineKeyboardButton("⏪ 1 h antes", callback_data="hora:-60"),
         InlineKeyboardButton("⏩ 1 h después", callback_data="hora:60")],
        [InlineKeyboardButton("🚛 Convoy (simulado)", callback_data="convoy")]])

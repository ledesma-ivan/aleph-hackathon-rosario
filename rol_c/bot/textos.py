"""Todos los textos que ve el chofer y los botones compartidos."""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup

from .catalogo import hhmm

NOMBRE = "Copiloto Cosecha"
BTN_NUEVA, BTN_REPORTAR, BTN_PARADA = "🚚 Nueva bajada", "🚨 Reportar ataque", "🅿️ Parada segura"
BTN_UBICACION, BTN_EJEMPLO = "📍 Mi ubicación", "📍 Ejemplo Rafaela"
BTN_CANCELAR, BTN_DEJAR = "❌ Cancelar", "👌 Está bien así"
BTN_DEMO_A, BTN_DEMO_B = "🎬 Caso A · ventana de día", "🌙 Caso B · temprano/noche"
EJEMPLO = (-31.2503, -61.4917)  # centro de Rafaela

MENU = ReplyKeyboardMarkup(
    [[BTN_NUEVA], [BTN_REPORTAR, BTN_PARADA], [BTN_DEMO_A, BTN_DEMO_B]],
    resize_keyboard=True, is_persistent=True,
    input_field_placeholder="Elegí con los botones 👇")

SEM = {"EN_VENTANA": "🟢 EN VENTANA",
       "MUY_TEMPRANO_MULTA": "🟡 MUY TEMPRANO (multa)",
       "TARDE_FUERA_TURNO": "🔴 FUERA DE TURNO"}

BIENVENIDA = (f"Hola 👋 Soy {NOMBRE}. Usame *parado*; en ruta no toques el celular.\n"
              "📍 Primero, ¿dónde estás?")
PIDE_TERMINAL = "🏭 ¿A qué terminal bajás?"
PIDE_TURNO = "🕐 ¿Qué franja te dio STOP?"
CALCULANDO = "⏳ Calculando…"
NO_ENTENDI = "Tocá uno de los botones de abajo 👇"
CANCELADO = "Listo, cancelado. 👇"
SIN_MOTOR = ("⚠️ No pude calcular tu viaje: el servicio no responde.\n"
             "No te muestro datos inventados. Probá de nuevo en un momento.")
EJEMPLO_AVISO = "🧪 DATOS DE EJEMPLO, no son de tu viaje"
SIN_PLAN = "Primero tocá 🚚 Nueva bajada."
SIN_PARADA = "🅿️ Para este viaje todavía no tengo parada segura (SIN DATOS)."
ERROR = "😅 Algo falló, probá de nuevo con /start"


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
    ruta = "Ruta segura" if seg else "Viaje estimado"
    lineas = [
        f"{estado} · Turno {hhmm(ini)}–{hhmm(fin)} · {nombre_terminal}",
        f"🕐 Salí {hhmm(p.get('hora_sugerida_salida'))}{cruce} → llegás "
        f"{hhmm(rl.get('desde'))}–{hhmm(rl.get('hasta'))}",
        f"🛡️ {ruta}: {dur_txt} · riesgo {p.get('riesgo_boquilleo') or nivel(score)}",
    ]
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
    rutas = [[InlineKeyboardButton("🛡️ Ver segura", callback_data="ruta:segura"),
              InlineKeyboardButton("⚡ Ver directa", callback_data="ruta:directa")]]
    return InlineKeyboardMarkup((rutas if plan.get("rutas") else []) + [
        [InlineKeyboardButton("⏪ 1 h antes", callback_data="hora:-60"),
         InlineKeyboardButton("⏩ 1 h después", callback_data="hora:60")],
        [InlineKeyboardButton("🚛 Convoy (simulado)", callback_data="convoy")]])

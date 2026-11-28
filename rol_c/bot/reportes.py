"""Reporte en 2 toques, con opción de corregir la ubicación después."""
from uuid import uuid4
import time
from telegram import (InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton,
                      ReplyKeyboardMarkup, Update)
from telegram.ext import ContextTypes

from . import textos
from .clientes import enviar_reporte

TIPOS = {"boquilleo": "🌾 Boquilleo / robo",
         "piedras": "🪨 Piedras / bloqueo",
         "seguimiento": "🚗 Me siguen",
         "otro": "❓ Otro"}
PREGUNTA = "🚨 ¿Qué pasó? (si vas manejando, que reporte el acompañante)"


async def boton_reportar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    kb = InlineKeyboardMarkup([[InlineKeyboardButton(v, callback_data=f"ataque:{k}")]
                               for k, v in TIPOS.items()])
    await update.message.reply_text(PREGUNTA, reply_markup=kb)


UBICACION_RECIENTE_SEG = 300  # más vieja que esto, se vuelve a pedir


def anotar_gps(context, loc):
    context.user_data["ultima_ubicacion"] = (loc.latitude, loc.longitude)
    context.user_data["gps_ts"] = time.monotonic()


def _reciente(ts) -> bool:
    return ts is not None and time.monotonic() - ts < UBICACION_RECIENTE_SEG


async def _mandar(message, context, tipo: str, user_id: int):
    lat, lon = context.user_data["ultima_ubicacion"]
    origen = context.user_data.get("origen", "telegram")
    reintentable = context.user_data.get("reporte_reintentable")
    if not reintentable or (reintentable["tipo"], reintentable["lat"], reintentable["lon"]) != (tipo, lat, lon):
        reintentable = {"evento_id": str(uuid4()), "tipo": tipo, "lat": lat, "lon": lon}

    ok = await enviar_reporte(lat, lon, tipo, user_id, origen,
                              evento_id=reintentable["evento_id"])
    if ok:
        context.user_data.pop("reporte_reintentable", None)
        await message.reply_text(f"✅ Reporte enviado: {TIPOS[tipo]} (sin verificar).")
    else:
        context.user_data["reporte_reintentable"] = reintentable
        await message.reply_text(
            "📝 No pude enviarlo: el reporte no quedó registrado. "
            "Probá de nuevo cuando tengas señal.")


async def enviar_pendiente(message, context, user_id: int) -> bool:
    """Si había un reporte esperando ubicación, lo envía con la actual."""
    pendiente = context.user_data.pop("reporte_pendiente", None)
    if not pendiente or not _reciente(pendiente[1]):
        return False
    await _mandar(message, context, pendiente[0], user_id)
    return True


async def callback_ataque(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    tipo = q.data.split(":", 1)[1]
    if tipo not in TIPOS:
        return
    if _reciente(context.user_data.get("gps_ts")):  # 2 toques
        context.user_data.pop("reporte_pendiente", None)
        await _mandar(q.message, context, tipo, q.from_user.id)
        return
    context.user_data["reporte_pendiente"] = (tipo, time.monotonic())
    otra = textos.BTN_ULTIMA if "ultima_ubicacion" in context.user_data else textos.BTN_EJEMPLO
    teclado = ReplyKeyboardMarkup(
        [[KeyboardButton(textos.BTN_UBICACION, request_location=True)],
         [otra, textos.BTN_NO_REPORTAR]], resize_keyboard=True)
    await q.message.reply_text("📍 Tocá Mi ubicación para enviar el reporte.", reply_markup=teclado)


async def ubicacion_suelta(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ubicación fuera de "Nueva bajada": reporte pendiente o live location."""
    msg = update.effective_message
    anotar_gps(context, msg.location)
    if update.edited_message:  # live location: actualiza en silencio
        return
    if not await enviar_pendiente(msg, context, update.effective_user.id):
        await msg.reply_text("📍 Ubicación actualizada.", reply_markup=textos.MENU)


async def boton_ubicacion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Respuestas sin GPS al pedido de ubicación de un reporte."""
    texto = update.message.text
    pendiente = context.user_data.pop("reporte_pendiente", None)
    if pendiente and texto != textos.BTN_NO_REPORTAR and _reciente(pendiente[1]):
        if texto == textos.BTN_EJEMPLO:
            context.user_data["ultima_ubicacion"] = textos.EJEMPLO
        if "ultima_ubicacion" in context.user_data:
            await _mandar(update.message, context, pendiente[0], update.effective_user.id)
            return
    await update.message.reply_text(textos.NO_REPORTADO, reply_markup=textos.MENU)

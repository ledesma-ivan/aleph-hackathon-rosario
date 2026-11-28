"""Reporte en 2 toques, con opción de corregir la ubicación después."""
from uuid import uuid4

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


def _teclado_ubicacion(extra: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [[KeyboardButton(textos.BTN_UBICACION, request_location=True)], [extra]],
        resize_keyboard=True)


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


async def callback_ataque(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    tipo = q.data.split(":", 1)[1]
    if tipo not in TIPOS:
        return
    if "ultima_ubicacion" not in context.user_data:
        context.user_data["reporte_pendiente"] = tipo
        await q.message.reply_text("📍 ¿Dónde fue? Mandame tu ubicación.",
                                   reply_markup=_teclado_ubicacion(textos.BTN_EJEMPLO))
        return
    await _mandar(q.message, context, tipo, q.from_user.id)
    context.user_data["corregir"] = tipo
    await q.message.reply_text("Usé tu última ubicación. Si cambió, mandá la actual 👇",
                               reply_markup=_teclado_ubicacion(textos.BTN_DEJAR))


async def ubicacion_suelta(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ubicación fuera de "Nueva bajada": reporte pendiente, corrección o live location."""
    msg = update.effective_message
    context.user_data["ultima_ubicacion"] = (msg.location.latitude, msg.location.longitude)
    if update.edited_message:  # live location: actualiza en silencio
        return
    pendiente = context.user_data.pop("reporte_pendiente", None)
    corregir = context.user_data.pop("corregir", None)
    if pendiente or corregir:
        await _mandar(msg, context, pendiente or corregir, update.effective_user.id)
    await msg.reply_text("📍 Ubicación actualizada.", reply_markup=textos.MENU)


async def ejemplo_o_dejar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tipo = context.user_data.pop("reporte_pendiente", None)
    context.user_data.pop("corregir", None)
    if tipo and update.message.text == textos.BTN_EJEMPLO:
        context.user_data["ultima_ubicacion"] = textos.EJEMPLO
        await _mandar(update.message, context, tipo, update.effective_user.id)
    await update.message.reply_text("👍", reply_markup=textos.MENU)

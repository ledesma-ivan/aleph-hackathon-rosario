"""Conversación "Nueva bajada": ubicación → terminal → franja → semáforo."""
from telegram import KeyboardButton, ReplyKeyboardMarkup, Update
from telegram.ext import (CommandHandler, ContextTypes, ConversationHandler,
                          MessageHandler, filters)

from . import textos
from .callbacks import enviar_parada
from .catalogo import TERMINALES, TERMINALES_DATA, franjas
from .clientes import MotorNoDisponible, avisar_terminal, consultar_motor
from .paradas import seleccionar_parada

UBICACION, TERMINAL, TURNO = range(3)


def teclado(filas):
    return ReplyKeyboardMarkup(filas + [[textos.BTN_CANCELAR]], resize_keyboard=True)


async def inicio(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if context.args:  # deep link t.me/<bot>?start=jurado
        context.user_data["origen"] = "jurado" if context.args[0] == "jurado" else "telegram"
    kb = teclado([[KeyboardButton(textos.BTN_UBICACION, request_location=True)],
                  [textos.BTN_EJEMPLO]])
    await update.message.reply_text(textos.BIENVENIDA, reply_markup=kb, parse_mode="Markdown")
    return UBICACION


async def _pedir_terminal(update: Update, aviso: str = "") -> int:
    await update.message.reply_text(aviso + textos.PIDE_TERMINAL,
                                    reply_markup=teclado([[k] for k in TERMINALES]))
    return TERMINAL


async def recibir_ubicacion(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    loc = update.effective_message.location
    context.user_data["ultima_ubicacion"] = (loc.latitude, loc.longitude)
    return await _pedir_terminal(update)


async def ubicacion_ejemplo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["ultima_ubicacion"] = textos.EJEMPLO
    return await _pedir_terminal(update, "📍 Uso una ubicación de ejemplo (Rafaela).\n")


async def _pedir_turno(update: Update, context: ContextTypes.DEFAULT_TYPE, aviso: str = "") -> int:
    opciones = franjas()
    context.user_data["franjas"] = opciones  # las mismas que se mostraron
    f = list(opciones)
    await update.message.reply_text(aviso + textos.PIDE_TURNO,
                                    reply_markup=teclado([f[:2], f[2:]]))
    return TURNO


async def elegir_terminal(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["terminal"] = TERMINALES[update.message.text]
    return await _pedir_turno(update, context)


async def elegir_turno(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    turno = context.user_data.get("franjas", {}).get(update.message.text)
    if not turno:
        return await _pedir_turno(update, context, textos.NO_ENTENDI + "\n")
    ini, fin = turno
    lat, lon = context.user_data["ultima_ubicacion"]
    terminal = context.user_data["terminal"]
    await update.message.reply_text(textos.CALCULANDO, reply_markup=textos.MENU)
    try:
        plan = await consultar_motor(lat, lon, terminal, ini, fin)
    except MotorNoDisponible:
        context.user_data.pop("plan", None)  # que no quede el viaje anterior
        aviso = await avisar_terminal(terminal, None)
        await update.message.reply_text(textos.SIN_MOTOR + "\n" + aviso, reply_markup=textos.MENU)
        return ConversationHandler.END
    context.user_data.update(plan=plan, turno=turno, terminal_plan=terminal)
    plan["turno_inicio"] = ini
    if plan.get("estado_stop") == "MUY_TEMPRANO_MULTA":
        plan["parada_segura"] = seleccionar_parada(plan, terminal)
    aviso = await avisar_terminal(terminal, plan)
    await update.message.reply_text(
        textos.resumen(plan, TERMINALES_DATA[terminal]["nombre"], ini, fin) + "\n" + aviso,
        reply_markup=textos.botones_plan(plan))
    await enviar_parada(update.message, plan)
    return ConversationHandler.END


async def cancelar(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text(textos.CANCELADO, reply_markup=textos.MENU)
    return ConversationHandler.END


async def no_entendi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(textos.NO_ENTENDI)  # no cambia de estado


def _exacto(texto: str):
    return filters.Text([texto])


conv_bajada = ConversationHandler(
    entry_points=[CommandHandler("start", inicio),
                  MessageHandler(_exacto(textos.BTN_NUEVA), inicio)],
    states={
        UBICACION: [MessageHandler(filters.LOCATION, recibir_ubicacion),
                    MessageHandler(_exacto(textos.BTN_EJEMPLO), ubicacion_ejemplo),
                    CommandHandler("demo", ubicacion_ejemplo)],
        TERMINAL: [MessageHandler(filters.Text(list(TERMINALES)), elegir_terminal)],
        TURNO: [MessageHandler(filters.Regex(r"^(🕑|🌅) "), elegir_turno)],
    },
    fallbacks=[CommandHandler("cancelar", cancelar),
               MessageHandler(_exacto(textos.BTN_CANCELAR), cancelar),
               MessageHandler(_exacto(textos.BTN_NUEVA), inicio),
               MessageHandler(filters.TEXT, no_entendi)],
    allow_reentry=True,
    conversation_timeout=600,
)

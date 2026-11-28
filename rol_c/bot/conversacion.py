"""Conversación "Nueva bajada": ubicación → terminal → franja → semáforo."""
from datetime import datetime

from telegram import KeyboardButton, ReplyKeyboardMarkup, Update
from telegram.ext import (CommandHandler, ContextTypes, ConversationHandler,
                          MessageHandler, filters)

from . import textos
from .callbacks import enviar_parada
from .catalogo import LOCALIDADES, TERMINALES, TERMINALES_DATA, ahora, franjas
from .clientes import MotorNoDisponible, avisar_terminal, consultar_motor
from .paradas import seleccionar_parada
from .reportes import anotar_gps, enviar_pendiente

UBICACION, TERMINAL, TURNO = range(3)


def teclado(filas):
    return ReplyKeyboardMarkup(filas + [[textos.BTN_REPORTAR, textos.BTN_CANCELAR]],
                               resize_keyboard=True)


async def inicio(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.pop("reporte_pendiente", None)
    if context.args:  # deep link t.me/<bot>?start=jurado
        context.user_data["origen"] = "jurado" if context.args[0] == "jurado" else "telegram"
    pueblos = list(LOCALIDADES)
    kb = teclado([[KeyboardButton(textos.BTN_UBICACION, request_location=True)]]
                 + [pueblos[i:i + 2] for i in range(0, len(pueblos), 2)])
    await update.message.reply_text(textos.BIENVENIDA, reply_markup=kb, parse_mode="Markdown")
    return UBICACION


async def _pedir_terminal(update: Update, aviso: str = "") -> int:
    await update.message.reply_text(aviso + textos.PIDE_TERMINAL,
                                    reply_markup=teclado([[k] for k in TERMINALES]))
    return TERMINAL


async def recibir_ubicacion(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    loc = update.effective_message.location
    anotar_gps(context, loc)
    # si estaba reportando, la ubicación es del reporte y no de un viaje nuevo
    if await enviar_pendiente(update.effective_message, context, update.effective_user.id):
        return ConversationHandler.END
    context.user_data["desde"] = "tu ubicación"
    return await _pedir_terminal(update)


async def elegir_localidad(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    # /demo no es un botón: usa Rafaela
    nombre = update.message.text if update.message.text in LOCALIDADES else "🏘️ Rafaela"
    context.user_data["ultima_ubicacion"] = LOCALIDADES[nombre]
    context.user_data["desde"] = nombre.split(" ", 1)[1]
    return await _pedir_terminal(update, f"📍 Salís desde {context.user_data['desde']}.\n")


def _es_de_manana(boton: str) -> bool:
    return boton.startswith("🌅")


async def _pedir_turno(update: Update, context: ContextTypes.DEFAULT_TYPE, aviso: str = "") -> int:
    """Primer paso: el día. Solo se ofrece Hoy si queda alguna franja."""
    opciones = franjas()
    context.user_data["franjas"] = opciones  # las mismas que se van a mostrar
    dias = [textos.BTN_MANANA]
    if not all(_es_de_manana(k) for k in opciones):
        dias.insert(0, textos.BTN_HOY)
    await update.message.reply_text(aviso + textos.PIDE_DIA, reply_markup=teclado([dias]))
    return TURNO


async def elegir_dia(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    manana = update.message.text == textos.BTN_MANANA
    f = [k for k in context.user_data.get("franjas", {}) if _es_de_manana(k) == manana]
    if not f:
        return await _pedir_turno(update, context)
    await update.message.reply_text(
        textos.PIDE_TURNO, reply_markup=teclado([f[i:i + 2] for i in range(0, len(f), 2)]))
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
        salida = plan.get("hora_sugerida_salida")
        momento = ahora().replace(microsecond=0)
        if salida and datetime.fromisoformat(salida) < momento:
            # el viaje no entra antes de la franja: se recalcula saliendo ya
            plan = await consultar_motor(lat, lon, terminal, ini, fin,
                                         hora_probada=momento.isoformat())
            plan.update(hora_sugerida_salida=momento.isoformat(), salida_pasada=True)
    except MotorNoDisponible:
        context.user_data.pop("plan", None)  # que no quede el viaje anterior
        aviso = await avisar_terminal(terminal, None)
        await update.message.reply_text(textos.SIN_MOTOR + "\n" + aviso, reply_markup=textos.MENU)
        return ConversationHandler.END
    plan["desde"] = context.user_data.get("desde")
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
                    MessageHandler(filters.Text(list(LOCALIDADES)), elegir_localidad),
                    CommandHandler("demo", elegir_localidad)],
        TERMINAL: [MessageHandler(filters.Text(list(TERMINALES)), elegir_terminal)],
        TURNO: [MessageHandler(filters.Text([textos.BTN_HOY, textos.BTN_MANANA]), elegir_dia),
                MessageHandler(filters.Regex(r"^(🕑|🌅) "), elegir_turno)],
    },
    fallbacks=[CommandHandler("cancelar", cancelar),
               MessageHandler(_exacto(textos.BTN_CANCELAR), cancelar),
               MessageHandler(_exacto(textos.BTN_NUEVA), inicio),
               MessageHandler(filters.TEXT, no_entendi)],
    allow_reentry=True,
    conversation_timeout=600,
)

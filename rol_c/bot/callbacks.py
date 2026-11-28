"""Botones del resultado: rutas, probar otra hora, convoy y parada segura."""
import os
from datetime import datetime, timedelta
from pathlib import Path

from telegram import Update
from telegram.ext import ContextTypes

from . import textos
from .catalogo import TERMINALES_DATA, ahora, dia_hora
from .clientes import MotorNoDisponible, avisar_terminal, consultar_motor

IMG = Path(__file__).resolve().parent.parent / "seed" / "img"


async def enviar_parada(message, plan: dict):
    p = plan.get("parada_segura")
    if p:
        await message.reply_venue(latitude=p["lat"], longitude=p["lon"],
                                  title=f"🅿️ {p.get('nombre', 'Parada segura')}",
                                  address=p.get("direccion") or "Seguridad simulada")


async def callback_ruta(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    plan = context.user_data.get("plan")
    if not plan:
        await q.message.reply_text(textos.SIN_PLAN)
        return
    await q.message.reply_text(textos.comparar(plan))
    png = IMG / f"rutas_{context.user_data.get('terminal_plan')}.png"
    if png.exists():
        with open(png, "rb") as f:
            await q.message.reply_photo(
                f, caption="🛡️ Segura (borde negro) vs ⚡ Directa (borde gris)")


async def callback_hora(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    ud = context.user_data
    base = (ud.get("plan") or {}).get("hora_sugerida_salida")
    if not base or "turno" not in ud:
        await q.message.reply_text(textos.SIN_PLAN)
        return
    hora = (datetime.fromisoformat(base) + timedelta(minutes=int(q.data.split(":")[1]))).isoformat()
    ini, fin = ud["turno"]
    lat, lon = ud["ultima_ubicacion"]
    terminal = ud["terminal_plan"]
    if datetime.fromisoformat(hora) < ahora():
        await q.message.reply_text(textos.YA_SALIO)
        return
    try:
        plan = await consultar_motor(lat, lon, terminal, ini, fin, hora_probada=hora)
    except MotorNoDisponible:
        aviso = await avisar_terminal(terminal, None)
        await q.message.reply_text(textos.SIN_MOTOR + "\n" + aviso)
        return
    # el motor puede devolver otra sugerencia: mostramos la hora que probó el chofer
    ud["plan"] = {**plan, "hora_sugerida_salida": hora, "salida_pasada": False,
                  "desde": ud["plan"].get("desde")}
    aviso = await avisar_terminal(terminal, ud["plan"])
    await q.message.reply_text(
        textos.resumen(ud["plan"], TERMINALES_DATA[terminal]["nombre"], ini, fin) + "\n" + aviso,
        reply_markup=textos.botones_plan(ud["plan"]))


async def _avisar_salida(context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(context.job.chat_id, context.job.data)


async def callback_avisar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    ud = context.user_data
    salida = (ud.get("plan") or {}).get("hora_sugerida_salida")
    if not salida:
        await q.message.reply_text(textos.SIN_PLAN)
        return
    cuando = datetime.fromisoformat(salida)
    if cuando <= ahora():
        await q.message.reply_text(textos.YA_SALIO)
        return
    chat = q.message.chat.id
    nombre = f"salida:{chat}"
    for job in context.job_queue.get_jobs_by_name(nombre):  # un solo aviso por chat
        job.schedule_removal()
    terminal = TERMINALES_DATA[ud["terminal_plan"]]["nombre"]
    aviso = f"🔔 ES HORA DE SALIR a {terminal} (salida {dia_hora(salida)})."
    confirmo = f"🔔 Listo: te escribo {dia_hora(salida)} para que salgas."
    prueba = int(os.getenv("AVISO_PRUEBA_SEG", "0") or 0)  # solo para mostrarlo en la demo
    if prueba > 0:
        cuando = timedelta(seconds=prueba)
        aviso = "🧪 AVISO DE PRUEBA\n" + aviso
        confirmo = f"🧪 Modo prueba: el aviso llega en {prueba} segundos, no a la hora real."
    context.job_queue.run_once(_avisar_salida, cuando, chat_id=chat, name=nombre, data=aviso)
    await q.message.reply_text(confirmo)


async def callback_convoy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await q.message.reply_text("🚛 Convoy (simulado): 2 camiones salen a la misma hora que vos.\n"
                               "En la versión real te avisaríamos cuando estén cerca.")


async def parada_segura(update: Update, context: ContextTypes.DEFAULT_TYPE):
    plan = context.user_data.get("plan") or {}
    if not plan.get("parada_segura"):
        await update.message.reply_text(textos.SIN_PARADA if plan else textos.SIN_PLAN)
        return
    await enviar_parada(update.message, plan)

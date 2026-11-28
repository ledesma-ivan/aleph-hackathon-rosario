"""Botones del resultado: rutas, probar otra hora, convoy y parada segura."""
from datetime import datetime, timedelta, timezone
import os
from datetime import datetime, timedelta
from pathlib import Path

from telegram import Update
from telegram.ext import ContextTypes

from . import textos
from .catalogo import TERMINALES_DATA, ahora, dia_hora
from .clientes import MotorNoDisponible, avisar_terminal, consultar_motor, consultar_motor_demo
from .paradas import seleccionar_parada

IMG = Path(__file__).resolve().parent.parent / "seed" / "img"


async def enviar_parada(message, plan: dict):
    p = plan.get("parada_segura")
    if p:
        await message.reply_venue(latitude=p["lat"], longitude=p["lon"],
                                  title=f"🅿️ {p.get('nombre', 'Parada candidata')}",
                                  address=p.get("direccion") or "Ubicación por verificar")


        if p.get("estado") == "por_verificar":
            await message.reply_text(
                f"Parada candidata por verificar · {p.get('distancia_km_al_puerto', '?')} km del puerto. "
                f"El cruce del anillo se habilita desde las {p.get('hora_objetivo', '—')} (estimado); "
                "considerá el traslado desde la parada. Iluminación, cupo y seguridad sin confirmar.")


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
                   "desde": (ud.get("plan") or {}).get("desde")}
    ud["plan"]["turno_inicio"] = ini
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


async def ejecutar_caso_demo(update: Update, context: ContextTypes.DEFAULT_TYPE, caso: str):
    ahora = datetime.now(timezone(timedelta(hours=-3)))
    fecha = (ahora + timedelta(days=1)).date()
    if caso == "A":
        terminal, hora_turno, duracion = "COFCO_PGSM", "14:00", 87
        etiqueta = "Caso A · llegada en ventana diurna"
        ini = datetime.fromisoformat(f"{fecha}T{hora_turno}:00-03:00")
        salida = ini - timedelta(minutes=duracion + 10)
    else:
        terminal, hora_turno, duracion = "UNIDAD_6", "04:00", 89
        etiqueta = "Caso B · cruce nocturno temprano"
        ini = datetime.fromisoformat(f"{fecha}T{hora_turno}:00-03:00")
        salida = ini - timedelta(hours=2, minutes=30) - timedelta(minutes=duracion) + timedelta(minutes=40)
    fin = ini + timedelta(hours=1)
    plan = consultar_motor_demo(terminal, ini.isoformat(), fin.isoformat(), salida.isoformat())
    plan["turno_inicio"] = ini.isoformat()
    if plan.get("estado_stop") == "MUY_TEMPRANO_MULTA":
        plan["parada_segura"] = seleccionar_parada(plan, terminal)
    context.user_data.update(plan=plan, turno=(ini.isoformat(), fin.isoformat()),
                             terminal_plan=terminal, ultima_ubicacion=(-31.2503, -61.4917),
                             demo=caso)
    aviso = await avisar_terminal(terminal, plan)
    await update.effective_message.reply_text(
        f"🧪 {etiqueta} · datos locales de demo; clima: SIN DATOS.\n" +
        textos.resumen(plan, TERMINALES_DATA[terminal]["nombre"], ini.isoformat(), fin.isoformat()) +
        "\n" + aviso, reply_markup=textos.botones_plan(plan))
    await enviar_parada(update.effective_message, plan)


async def callback_demo_a(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await ejecutar_caso_demo(update, context, "A")


async def callback_demo_b(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await ejecutar_caso_demo(update, context, "B")


async def parada_segura(update: Update, context: ContextTypes.DEFAULT_TYPE):
    plan = context.user_data.get("plan") or {}
    if plan.get("estado_stop") == "MUY_TEMPRANO_MULTA":
        plan["parada_segura"] = seleccionar_parada(
            plan, context.user_data.get("terminal_plan", ""))
    if not plan.get("parada_segura"):
        await update.message.reply_text(textos.SIN_PARADA if plan else textos.SIN_PLAN)
        return
    await enviar_parada(update.message, plan)

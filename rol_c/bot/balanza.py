"""Cálculo del faltante y comando de pesaje al cierre del viaje."""
import re
from uuid import uuid4

from telegram import Update
from telegram.ext import ContextTypes

from .clientes import enviar_balanza

UMBRAL_FALTANTE = 0.02


def calcular_faltante(kg_carta: int, kg_balanza: int, umbral: float = UMBRAL_FALTANTE) -> dict:
    if isinstance(kg_carta, bool) or isinstance(kg_balanza, bool) or kg_carta <= 0 or kg_balanza <= 0:
        raise ValueError("Los dos pesos deben ser enteros positivos")
    if not 0 <= umbral < 1:
        raise ValueError("El umbral debe ser una proporción entre 0 y 1")
    faltante = max(0, kg_carta - kg_balanza)
    porcentaje = faltante / kg_carta * 100
    return {"kg_carta": kg_carta, "kg_balanza": kg_balanza, "faltante_kg": faltante,
            "faltante_pct": porcentaje, "anormal": porcentaje > umbral * 100}


async def comando_balanza(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if len(args) != 2 or any(not re.fullmatch(r"\d+", x) for x in args):
        await update.effective_message.reply_text("Uso: /balanza KG_CARTA KG_BALANZA (ej.: /balanza 49300 43940)")
        return
    try:
        resultado = calcular_faltante(int(args[0]), int(args[1]))
    except ValueError as error:
        await update.effective_message.reply_text(str(error))
        return
    estado = "⚠️ Faltante anormal" if resultado["anormal"] else "Pesaje dentro del umbral"
    resumen = (f"{estado}: {resultado['faltante_kg']:,} kg "
               f"({resultado['faltante_pct']:.1f}%).".replace(",", "."))
    ubicacion = context.user_data.get("ultima_ubicacion")
    guardado = await enviar_balanza(resultado, str(uuid4()), update.effective_user.id, ubicacion)
    if guardado:
        resumen += (" Reporte pendiente de verificación guardado. "
                    + ("Aparecerá en el mapa con la última ubicación." if ubicacion
                       else "Sin ubicación asociada, no se dibuja en el mapa."))
    else:
        resumen += " No se pudo persistir: el mapa no se actualizó."
    await update.effective_message.reply_text(resumen)

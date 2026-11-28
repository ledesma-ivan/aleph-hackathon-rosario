import logging
import os

from dotenv import load_dotenv

load_dotenv()

from telegram import Update
from telegram.ext import (Application, CallbackQueryHandler, ContextTypes, CommandHandler,
                          MessageHandler, filters)

from . import textos
from .callbacks import (callback_avisar, callback_convoy, callback_hora, callback_ruta,
                        parada_segura, callback_demo_a, callback_demo_b)
from .conversacion import conv_bajada
from .reportes import boton_reportar, boton_ubicacion, callback_ataque, ubicacion_suelta
from .balanza import comando_balanza

logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO,
                    handlers=[logging.StreamHandler(),
                              logging.FileHandler("bot.log", encoding="utf-8")])
logging.getLogger("httpx").setLevel(logging.WARNING)  # httpx loguea la URL con el token
log = logging.getLogger("bot")


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE):
    log.error("Error manejando update", exc_info=context.error)
    if isinstance(update, Update) and update.effective_message:
        await update.effective_message.reply_text(textos.ERROR)


async def sin_contexto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(textos.NO_ENTENDI, reply_markup=textos.MENU)


def construir(token: str) -> Application:
    app = Application.builder().token(token).build()
    # Botones del menú ANTES de la conversación: funcionan en cualquier estado
    app.add_handler(MessageHandler(filters.Text([textos.BTN_REPORTAR]), boton_reportar))
    app.add_handler(MessageHandler(filters.Text([textos.BTN_PARADA]), parada_segura))
    app.add_handler(MessageHandler(filters.Text([textos.BTN_DEMO_A]), callback_demo_a))
    app.add_handler(MessageHandler(filters.Text([textos.BTN_DEMO_B]), callback_demo_b))
    app.add_handler(CommandHandler("balanza", comando_balanza))
    app.add_handler(CallbackQueryHandler(callback_ataque, pattern="^ataque:"))
    app.add_handler(CallbackQueryHandler(callback_ruta, pattern="^ruta:"))
    app.add_handler(CallbackQueryHandler(callback_hora, pattern="^hora:"))
    app.add_handler(CallbackQueryHandler(callback_convoy, pattern="^convoy$"))
    app.add_handler(CallbackQueryHandler(callback_avisar, pattern="^avisar$"))
    app.add_handler(MessageHandler(filters.Text(
        [textos.BTN_ULTIMA, textos.BTN_EJEMPLO, textos.BTN_NO_REPORTAR]), boton_ubicacion))
    app.add_handler(conv_bajada)
    # DESPUÉS: ubicaciones y botones que la conversación no tomó
    app.add_handler(MessageHandler(filters.LOCATION, ubicacion_suelta))
    # que el bot nunca quede mudo (p. ej. botones viejos después de 10 minutos)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, sin_contexto))
    app.add_error_handler(on_error)
    return app


def main():
    token = os.getenv("TELEGRAM_TOKEN", "")
    if ":" not in token:
        raise SystemExit("Falta TELEGRAM_TOKEN en el archivo .env (copiá .env.example a .env).")
    construir(token).run_polling(drop_pending_updates=True, allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()

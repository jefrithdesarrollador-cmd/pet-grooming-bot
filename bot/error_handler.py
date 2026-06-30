"""
Manejador global de errores del bot de Telegram.

Captura excepciones no manejadas durante la ejecución del bot,
las registra tanto en el sistema de logging local como en la
hoja de Logs de Google Sheets, y notifica al administrador
en caso de errores críticos.
"""

import html
import traceback
import logging

from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Captura y procesa errores globales del bot.

    Registra el error en el log local y en Google Sheets si
    la conexión está disponible. Evita que el bot se detenga
    por excepciones no controladas.

    Args:
        update: Actualización que causó el error.
        context: Contexto con información del error.
    """
    logger.error(
        "Excepción no manejada mientras se procesaba una actualización:",
        exc_info=context.error,
    )

    tb_list = traceback.format_exception(
        None, context.error, context.error.__traceback__
    )
    tb_str = "".join(tb_list)

    error_message = (
        f"Excepción al manejar una actualización:\n"
        f"update = {html.escape(str(update))}\n\n"
        f"context.error = {html.escape(str(context.error))}\n\n"
        f"```\n{tb_str[:1500]}\n```"
    )

    try:
        db = context.application.bot_data.get("db")
        if db:
            db.log_event("ERROR", "error_handler", tb_str[:500])
    except Exception:
        pass

    try:
        admin_ids = context.application.bot_data.get("admin_ids", [])
        for admin_id in admin_ids:
            await context.bot.send_message(
                chat_id=admin_id,
                text=f"⚠️ *Error crítico en el bot*\n\n{error_message[:3500]}",
                parse_mode="HTML",
            )
    except Exception:
        pass

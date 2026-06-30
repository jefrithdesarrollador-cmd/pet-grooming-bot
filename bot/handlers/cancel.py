"""
Handler de cancelación de citas por ID.

Permite a los usuarios cancelar sus citas proporcionando
el ID único generado durante el agendamiento.
"""

import logging

from telegram import Update
from telegram.ext import (
    CommandHandler,
    ConversationHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

from bot.states import states
from services.appointment_service import AppointmentService

logger = logging.getLogger(__name__)


async def cancel_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Solicita el ID de la cita a cancelar.

    Args:
        update: Actualización de Telegram.
        context: Contexto de la conversación.

    Returns:
        Estado CANCEL_ID.
    """
    await update.message.reply_text(
        "🔢 Ingresa el *ID de la cita* que deseas cancelar.\n"
        "(Ejemplo: APT-20260715-0001)\n\n"
        "Para salir, escribe /cancelar",
        parse_mode="Markdown",
    )
    return states.CANCEL_ID


async def cancel_by_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Procesa la cancelación de una cita por ID.

    Args:
        update: Actualización de Telegram.
        context: Contexto de la conversación.

    Returns:
        ConversationHandler.END.
    """
    appointment_id = update.message.text.strip()
    telegram_id = update.effective_user.id if update.effective_user else 0

    apt_service: AppointmentService = context.application.bot_data["appointment_service"]
    success, message = apt_service.cancel_appointment_by_id(
        appointment_id, telegram_id
    )

    if success:
        await update.message.reply_text(f"✅ {message}")
    else:
        await update.message.reply_text(f"❌ {message}")

    return ConversationHandler.END


async def cancel_abort(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Aborta el proceso de cancelación.

    Args:
        update: Actualización de Telegram.
        context: Contexto de la conversación.

    Returns:
        ConversationHandler.END.
    """
    await update.message.reply_text("Operación cancelada.")
    return ConversationHandler.END


def build_cancel_handler() -> ConversationHandler:
    """Construye el ConversationHandler para cancelación de citas.

    Returns:
        ConversationHandler configurado.
    """
    return ConversationHandler(
        entry_points=[CommandHandler("cancelarcita", cancel_start)],
        states={
            states.CANCEL_ID: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, cancel_by_id),
            ],
        },
        fallbacks=[CommandHandler("cancelar", cancel_abort)],
    )

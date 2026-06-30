"""
Handlers de comandos administrativos.

Comandos restringidos a administradores mediante ADMIN_IDS:
/adm admin, /citashoy, /estadisticas, /miscitas
"""

import logging

from telegram import Update
from telegram.ext import CommandHandler, ContextTypes

from services.admin_service import AdminService
from services.appointment_service import AppointmentService

logger = logging.getLogger(__name__)


async def cmd_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Muestra el panel de administración.

    Args:
        update: Actualización de Telegram.
        context: Contexto de la conversación.
    """
    telegram_id = update.effective_user.id if update.effective_user else 0
    admin_service: AdminService = context.application.bot_data["admin_service"]

    if not admin_service.is_admin(telegram_id):
        await update.message.reply_text("⛔ No tienes permisos de administrador.")
        return

    await update.message.reply_text(
        "🛡️ *Panel de administración*\n\n"
        "Comandos disponibles:\n"
        "/citashoy — Ver citas del día\n"
        "/estadisticas — Estadísticas generales\n"
        "/miscitas — Ver mis citas agendadas",
        parse_mode="Markdown",
    )


async def cmd_citas_hoy(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Muestra las citas del día actual (solo admin).

    Args:
        update: Actualización de Telegram.
        context: Contexto de la conversación.
    """
    telegram_id = update.effective_user.id if update.effective_user else 0
    admin_service: AdminService = context.application.bot_data["admin_service"]

    if not admin_service.is_admin(telegram_id):
        await update.message.reply_text("⛔ No tienes permisos de administrador.")
        return

    report = admin_service.format_today_report()
    await update.message.reply_text(report, parse_mode="Markdown")


async def cmd_estadisticas(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Muestra estadísticas generales (solo admin).

    Args:
        update: Actualización de Telegram.
        context: Contexto de la conversación.
    """
    telegram_id = update.effective_user.id if update.effective_user else 0
    admin_service: AdminService = context.application.bot_data["admin_service"]

    if not admin_service.is_admin(telegram_id):
        await update.message.reply_text("⛔ No tienes permisos de administrador.")
        return

    stats = admin_service.get_statistics()
    await update.message.reply_text(stats, parse_mode="Markdown")


async def cmd_mis_citas(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Muestra las citas del usuario actual.

    Args:
        update: Actualización de Telegram.
        context: Contexto de la conversación.
    """
    telegram_id = update.effective_user.id if update.effective_user else 0
    apt_service: AppointmentService = context.application.bot_data["appointment_service"]

    appointments = apt_service.get_user_appointments(telegram_id)
    if not appointments:
        await update.message.reply_text(
            "📋 No tienes citas agendadas.\nUsa /start para agendar una."
        )
        return

    lines: list[str] = [f"📋 *Tus citas ({len(appointments)})*\n"]
    for apt in sorted(appointments, key=lambda a: a.appointment_date + a.appointment_time):
        status_icon = "✅" if apt.status == "CONFIRMED" else "❌" if apt.status == "CANCELLED" else "⏳"
        lines.append(
            f"{status_icon} `{apt.appointment_id}`\n"
            f"   📅 {apt.appointment_date} ⏰ {apt.appointment_time}\n"
            f"   ✂️ {apt.service}"
        )

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Muestra el mensaje de ayuda.

    Args:
        update: Actualización de Telegram.
        context: Contexto de la conversación.
    """
    await update.message.reply_text(
        "🐾 *Ayuda del Bot de Agendamiento*\n\n"
        "*Comandos disponibles:*\n"
        "/start — Agendar una nueva cita\n"
        "/cancelarcita — Cancelar una cita existente\n"
        "/miscitas — Ver tus citas agendadas\n"
        "/help — Mostrar esta ayuda\n\n"
        "⚠️ *Importante:* Guarda el ID de tu cita.\n"
        "Lo necesitarás para cancelar o consultar.",
        parse_mode="Markdown",
    )

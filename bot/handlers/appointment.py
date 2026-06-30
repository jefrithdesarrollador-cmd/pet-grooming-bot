"""
Handler principal del flujo de agendamiento de citas.

Implementa un ConversationHandler de 8 estados que guía al usuario
paso a paso: nombre → teléfono → mascota → raza → servicio →
fecha → hora → confirmación.
"""

import logging
from datetime import datetime

from telegram import Update
from telegram.ext import (
    CallbackQueryHandler,
    CommandHandler,
    ConversationHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

from bot.states import states
from bot.keyboards.keyboards import (
    build_services_keyboard,
    build_slots_keyboard,
    build_confirm_keyboard,
)
from bot.validators.validators import validate_date, validate_time, validate_not_empty
from services.appointment_service import AppointmentService
from database.interface import DatabaseInterface

logger = logging.getLogger(__name__)

NAME, PHONE, PET_NAME, PET_BREED, SERVICE, DATE, TIME, CONFIRM = (
    states.NAME,
    states.PHONE,
    states.PET_NAME,
    states.PET_BREED,
    states.SERVICE,
    states.DATE,
    states.TIME,
    states.CONFIRM,
)


def _get_db(context: ContextTypes.DEFAULT_TYPE) -> DatabaseInterface:
    """Obtiene la instancia de base de datos del contexto."""
    return context.application.bot_data["db"]


def _get_appointment_service(context: ContextTypes.DEFAULT_TYPE) -> AppointmentService:
    """Obtiene el servicio de citas del contexto."""
    return context.application.bot_data["appointment_service"]


# ── Entrada al flujo ──────────────────────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Inicia el flujo de agendamiento.

    Args:
        update: Actualización de Telegram.
        context: Contexto de la conversación.

    Returns:
        Siguiente estado (NAME).
    """
    await update.message.reply_text(
        "🐾 *¡Bienvenido al sistema de agendamiento!*\n\n"
        "Te guiaré paso a paso para agendar la cita de tu mascota.\n\n"
        "Para cancelar en cualquier momento, escribe /cancelar\n\n"
        "👇 *Paso 1 de 7:* ¿Cuál es tu nombre completo?",
        parse_mode="Markdown",
    )
    return NAME


# ── Paso 1: Nombre ────────────────────────────────────────────────

async def name_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Recibe y valida el nombre del cliente.

    Args:
        update: Actualización de Telegram.
        context: Contexto de la conversación.

    Returns:
        Siguiente estado (PHONE).
    """
    name = update.message.text.strip()
    valid, msg = validate_not_empty(name, "nombre")
    if not valid:
        await update.message.reply_text(f"⚠️ {msg}\nIntenta de nuevo:")
        return NAME

    context.user_data["client_name"] = name
    await update.message.reply_text(
        f"✅ Nombre registrado: *{name}*\n\n"
        "👇 *Paso 2 de 7:* Ingresa tu número de teléfono:\n"
        "(ej: 04141234567 o +584141234567)",
        parse_mode="Markdown",
    )
    return PHONE


# ── Paso 2: Teléfono ──────────────────────────────────────────────

async def phone_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Recibe y valida el teléfono del cliente.

    Args:
        update: Actualización de Telegram.
        context: Contexto de la conversación.

    Returns:
        Siguiente estado (PET_NAME).
    """
    phone = update.message.text.strip()
    from bot.validators.validators import validate_phone

    if not validate_phone(phone):
        await update.message.reply_text(
            "⚠️ Teléfono inválido. Usa un formato como 04141234567.\n"
            "Intenta de nuevo:"
        )
        return PHONE

    context.user_data["client_phone"] = phone
    await update.message.reply_text(
        f"✅ Teléfono registrado: *{phone}*\n\n"
        "👇 *Paso 3 de 7:* ¿Cómo se llama tu mascota?",
        parse_mode="Markdown",
    )
    return PET_NAME


# ── Paso 3: Nombre de la mascota ──────────────────────────────────

async def pet_name_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Recibe y valida el nombre de la mascota.

    Args:
        update: Actualización de Telegram.
        context: Contexto de la conversación.

    Returns:
        Siguiente estado (PET_BREED).
    """
    pet_name = update.message.text.strip()
    valid, msg = validate_not_empty(pet_name, "nombre de la mascota")
    if not valid:
        await update.message.reply_text(f"⚠️ {msg}\nIntenta de nuevo:")
        return PET_NAME

    context.user_data["pet_name"] = pet_name
    await update.message.reply_text(
        f"✅ Mascota: *{pet_name}*\n\n"
        "👇 *Paso 4 de 7:* ¿Cuál es la raza de tu mascota?",
        parse_mode="Markdown",
    )
    return PET_BREED


# ── Paso 4: Raza ──────────────────────────────────────────────────

async def pet_breed_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Recibe y valida la raza de la mascota.

    Args:
        update: Actualización de Telegram.
        context: Contexto de la conversación.

    Returns:
        Siguiente estado (SERVICE).
    """
    breed = update.message.text.strip()
    valid, msg = validate_not_empty(breed, "raza")
    if not valid:
        await update.message.reply_text(f"⚠️ {msg}\nIntenta de nuevo:")
        return PET_BREED

    context.user_data["pet_breed"] = breed
    start_text = (
        f"✅ Raza: *{breed}*\n\n"
        "👇 *Paso 5 de 7:* Selecciona el servicio que deseas:"
    )

    db = _get_db(context)
    keyboard = build_services_keyboard(db)
    await update.message.reply_text(start_text, reply_markup=keyboard, parse_mode="Markdown")
    return SERVICE


# ── Paso 5: Servicio (callback query) ─────────────────────────────

async def service_selection(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Procesa la selección de servicio desde el teclado inline.

    Args:
        update: Actualización de Telegram (callback query).
        context: Contexto de la conversación.

    Returns:
        Siguiente estado (DATE).
    """
    query = update.callback_query
    await query.answer()

    data = query.data
    if data == "cancel":
        await cancel(update, context)
        return ConversationHandler.END

    service_name = data.replace("service_", "")
    context.user_data["service"] = service_name

    await query.edit_message_text(
        f"✅ Servicio seleccionado: *{service_name}*\n\n"
        "👇 *Paso 6 de 7:* Ingresa la fecha deseada:\n"
        f"Formato: DD/MM/YYYY (ej: {datetime.now().strftime('%d/%m/%Y')})\n"
        "(Máximo 30 días de anticipación, no domingos)",
        parse_mode="Markdown",
    )
    return DATE


# ── Paso 6: Fecha ─────────────────────────────────────────────────

async def date_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Recibe y valida la fecha, luego muestra los slots disponibles.

    Args:
        update: Actualización de Telegram.
        context: Contexto de la conversación.

    Returns:
        Siguiente estado (TIME).
    """
    date_str = update.message.text.strip()
    valid, msg = validate_date(date_str)
    if not valid:
        await update.message.reply_text(
            f"⚠️ {msg}\nIntenta de nuevo (formato DD/MM/YYYY):"
        )
        return DATE

    context.user_data["date"] = date_str

    apt_service = _get_appointment_service(context)
    available_slots = apt_service.get_available_slots_for_date(date_str)

    keyboard = build_slots_keyboard(available_slots, date_str)
    await update.message.reply_text(
        f"✅ Fecha: *{date_str}*\n\n"
        f"👇 *Paso 7 de 7:* Selecciona una hora disponible:",
        reply_markup=keyboard,
        parse_mode="Markdown",
    )
    return TIME


# ── Paso 7: Hora (callback query) ─────────────────────────────────

async def time_selection(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Procesa la selección de hora desde el teclado inline.

    Args:
        update: Actualización de Telegram (callback query).
        context: Contexto de la conversación.

    Returns:
        Siguiente estado (CONFIRM).
    """
    query = update.callback_query
    await query.answer()

    data = query.data
    if data == "cancel":
        await cancel(update, context)
        return ConversationHandler.END

    if data == "change_date":
        await query.edit_message_text(
            "Ingresa una nueva fecha (formato DD/MM/YYYY):"
        )
        return DATE

    if data == "noop":
        await query.edit_message_text(
            "No hay horarios disponibles para esta fecha.\n"
            "Ingresa otra fecha (DD/MM/YYYY) o /cancelar:"
        )
        return DATE

    time_str = data.replace("time_", "")
    context.user_data["time"] = time_str

    date_str = context.user_data.get("date", "")
    service = context.user_data.get("service", "")
    pet_name = context.user_data.get("pet_name", "")
    client_name = context.user_data.get("client_name", "")

    summary = (
        f"📋 *Confirma los datos de tu cita:*\n\n"
        f"👤 *Cliente:* {client_name}\n"
        f"🐾 *Mascota:* {pet_name}\n"
        f"✂️ *Servicio:* {service}\n"
        f"📅 *Fecha:* {date_str}\n"
        f"⏰ *Hora:* {time_str}\n\n"
        f"¿Confirmas la cita?"
    )

    keyboard = build_confirm_keyboard()
    await query.edit_message_text(summary, reply_markup=keyboard, parse_mode="Markdown")
    return CONFIRM


# ── Paso 8: Confirmación ──────────────────────────────────────────

async def confirm_appointment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Procesa la confirmación o cancelación final.

    Args:
        update: Actualización de Telegram (callback query).
        context: Contexto de la conversación.

    Returns:
        ConversationHandler.END.
    """
    query = update.callback_query
    await query.answer()

    if query.data == "cancel":
        await cancel(update, context)
        return ConversationHandler.END

    client_name = context.user_data.get("client_name", "")
    client_phone = context.user_data.get("client_phone", "")
    pet_name = context.user_data.get("pet_name", "")
    pet_breed = context.user_data.get("pet_breed", "")
    service = context.user_data.get("service", "")
    date_str = context.user_data.get("date", "")
    time_str = context.user_data.get("time", "")
    telegram_id = update.effective_user.id if update.effective_user else 0

    apt_service = _get_appointment_service(context)
    db = _get_db(context)
    success, message, appointment = apt_service.validate_and_create_appointment(
        name=client_name,
        phone=client_phone,
        pet_name=pet_name,
        pet_breed=pet_breed,
        service=service,
        date_str=date_str,
        time_str=time_str,
        telegram_id=telegram_id,
    )

    if success and appointment:
        try:
            db.log_event("INFO", "appointment", f"Cita creada: {appointment.appointment_id}")
        except Exception:
            pass

        await query.edit_message_text(
            f"✅ *¡Cita agendada con éxito!*\n\n"
            f"🔢 *ID de cita:* `{appointment.appointment_id}`\n"
            f"📅 *Fecha:* {date_str}\n"
            f"⏰ *Hora:* {time_str}\n"
            f"✂️ *Servicio:* {service}\n"
            f"🐾 *Mascota:* {pet_name}\n\n"
            f"⚠️ *Guarda este ID* para consultar o cancelar tu cita.\n"
            f"¡Te esperamos! 🐶",
            parse_mode="Markdown",
        )
        context.user_data.clear()
        return ConversationHandler.END

    await query.edit_message_text(
        f"❌ *Error al agendar:* {message}\n\n"
        "Usa /start para intentar de nuevo.",
        parse_mode="Markdown",
    )
    context.user_data.clear()
    return ConversationHandler.END


# ── Cancelación ───────────────────────────────────────────────────

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancela el flujo de agendamiento actual.

    Args:
        update: Actualización de Telegram.
        context: Contexto de la conversación.

    Returns:
        ConversationHandler.END.
    """
    context.user_data.clear()

    if update.callback_query:
        await update.callback_query.edit_message_text(
            "❌ Agendamiento cancelado.\nUsa /start para agendar una nueva cita."
        )
    elif update.message:
        await update.message.reply_text(
            "❌ Agendamiento cancelado.\nUsa /start para agendar una nueva cita."
        )

    return ConversationHandler.END


# ── Constructor del ConversationHandler ───────────────────────────

def build_appointment_handler() -> ConversationHandler:
    """Construye el ConversationHandler para el flujo de agendamiento.

    Returns:
        ConversationHandler configurado con todos los estados.
    """
    return ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, name_input)],
            PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, phone_input)],
            PET_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, pet_name_input)],
            PET_BREED: [MessageHandler(filters.TEXT & ~filters.COMMAND, pet_breed_input)],
            SERVICE: [CallbackQueryHandler(service_selection)],
            DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, date_input)],
            TIME: [CallbackQueryHandler(time_selection)],
            CONFIRM: [CallbackQueryHandler(confirm_appointment)],
        },
        fallbacks=[CommandHandler("cancelar", cancel)],
    )

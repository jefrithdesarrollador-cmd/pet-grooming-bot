"""
Generación de teclados inline para el bot de Telegram.

Proporciona funciones que construyen InlineKeyboardMarkup para
selección de servicios, horas disponibles, confirmación y
navegación del menú principal.
"""

from typing import Optional

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from config.settings import SERVICES
from database.interface import DatabaseInterface


def build_services_keyboard(db: Optional[DatabaseInterface] = None) -> InlineKeyboardMarkup:
    """Construye el teclado de selección de servicios.

    Usa el catálogo de la hoja Servicios si db está disponible,
    o la lista estática de settings.py como fallback.

    Args:
        db: Instancia de base de datos (opcional).

    Returns:
        InlineKeyboardMarkup con los servicios disponibles.
    """
    if db:
        try:
            catalog = db.get_service_catalog()
            if catalog:
                buttons = [
                    [InlineKeyboardButton(srv["Nombre"], callback_data=f"service_{srv['Nombre']}")]
                    for srv in catalog
                ]
                buttons.append([InlineKeyboardButton("Cancelar", callback_data="cancel")])
                return InlineKeyboardMarkup(buttons)
        except Exception:
            pass

    buttons = [
        [InlineKeyboardButton(srv, callback_data=f"service_{srv}")]
        for srv in SERVICES
    ]
    buttons.append([InlineKeyboardButton("Cancelar", callback_data="cancel")])
    return InlineKeyboardMarkup(buttons)


def build_slots_keyboard(
    available_slots: list[str], date_str: str
) -> InlineKeyboardMarkup:
    """Construye el teclado de selección de horarios disponibles.

    Args:
        available_slots: Lista de horas disponibles (HH:MM).
        date_str: Fecha seleccionada.

    Returns:
        InlineKeyboardMarkup con los slots disponibles.
    """
    if not available_slots:
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("No hay horarios disponibles", callback_data="noop")],
            [InlineKeyboardButton("Elegir otra fecha", callback_data="change_date")],
            [InlineKeyboardButton("Cancelar", callback_data="cancel")],
        ])

    buttons = [
        [InlineKeyboardButton(slot, callback_data=f"time_{slot}")]
        for slot in available_slots
    ]
    buttons.append([InlineKeyboardButton("Cancelar", callback_data="cancel")])
    return InlineKeyboardMarkup(buttons)


def build_confirm_keyboard() -> InlineKeyboardMarkup:
    """Construye el teclado de confirmación de cita.

    Returns:
        InlineKeyboardMarkup con opciones Confirmar / Cancelar.
    """
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Confirmar", callback_data="confirm_yes"),
            InlineKeyboardButton("❌ Cancelar", callback_data="cancel"),
        ],
    ])


def build_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Construye el teclado del menú principal.

    Returns:
        InlineKeyboardMarkup con opciones del menú.
    """
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📅 Agendar cita", callback_data="menu_appointment")],
        [InlineKeyboardButton("📋 Mis citas", callback_data="menu_my_appointments")],
        [InlineKeyboardButton("❌ Cancelar cita", callback_data="menu_cancel")],
        [InlineKeyboardButton("ℹ️ Ayuda", callback_data="menu_help")],
    ])

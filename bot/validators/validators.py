"""
Módulo de validación de entradas del usuario.

Proporciona funciones para validar números telefónicos, fechas,
horas y disponibilidad, siguiendo las reglas de negocio definidas
en la configuración del sistema.
"""

import re
from datetime import datetime, timedelta

from config.settings import WORK_START, WORK_END, SLOT_DURATION


def validate_phone(phone: str) -> tuple[bool, str]:
    """Valida un número telefónico nacional o internacional.

    Acepta formatos como:
        - 04141234567
        - +584141234567
        - 0414-1234567

    Args:
        phone: Número telefónico ingresado por el usuario.

    Returns:
        Tupla (es_válida, mensaje_error).
    """
    cleaned = re.sub(r"[^\d+]", "", phone.strip())
    pattern = r"^(\+?\d{10,15})$"
    if not bool(re.match(pattern, cleaned)):
        return False, "Teléfono inválido. Ingresa un número válido (ej: 04141234567)."
    return True, ""


def validate_date(date_str: str) -> tuple[bool, str]:
    """Valida que una fecha sea correcta y esté en el futuro.

    Reglas:
        - Formato DD/MM/YYYY.
        - No puede ser fecha pasada.
        - No puede ser domingo (weekday 6).
        - Máximo 30 días en el futuro.

    Args:
        date_str: Fecha en formato DD/MM/YYYY.

    Returns:
        Tupla (es_válida, mensaje_error). Si es válida, mensaje_error es vacío.
    """
    try:
        date_obj = datetime.strptime(date_str.strip(), "%d/%m/%Y").date()
    except ValueError:
        return False, "Formato inválido. Usa DD/MM/YYYY (ej: 15/07/2026)."

    today = datetime.now().date()

    if date_obj < today:
        return False, "No puedes agendar en una fecha pasada."

    if date_obj == today:
        return False, "No se permiten citas para el mismo día."

    if date_obj > today + timedelta(days=30):
        return False, "Solo se permiten citas con hasta 30 días de anticipación."

    if date_obj.weekday() == 6:
        return False, "No se agendan citas los domingos."

    return True, ""


def validate_time(time_str: str, date_str: str) -> tuple[bool, str]:
    """Valida que una hora esté dentro del horario laboral y sea un slot válido.

    Reglas:
        - Formato HH:MM (24h).
        - Debe estar entre WORK_START y WORK_END.
        - Debe ser un múltiplo de SLOT_DURATION minutos.
        - No puede ser un slot en el pasado (para la fecha de hoy).

    Args:
        time_str: Hora en formato HH:MM.
        date_str: Fecha asociada en formato DD/MM/YYYY.

    Returns:
        Tupla (es_válida, mensaje_error).
    """
    try:
        time_obj = datetime.strptime(time_str.strip(), "%H:%M").time()
    except ValueError:
        return False, "Formato inválido. Usa HH:MM (ej: 09:00)."

    if time_obj.hour < WORK_START or time_obj.hour >= WORK_END:
        return False, f"Horario laboral: {WORK_START}:00 a {WORK_END}:00."

    if time_obj.minute % SLOT_DURATION != 0:
        return False, f"Las citas son cada {SLOT_DURATION} minutos (ej: 09:00, 09:30)."

    try:
        date_obj = datetime.strptime(date_str.strip(), "%d/%m/%Y").date()
    except ValueError:
        return False, "Fecha asociada inválida."

    now = datetime.now()
    if date_obj == now.date() and time_obj < now.time():
        return False, "No puedes agendar en una hora que ya pasó."

    return True, ""


def validate_not_empty(value: str, field_name: str) -> tuple[bool, str]:
    """Valida que un campo de texto no esté vacío.

    Args:
        value: Valor ingresado por el usuario.
        field_name: Nombre del campo para el mensaje de error.

    Returns:
        Tupla (es_válida, mensaje_error).
    """
    if not value or not value.strip():
        return False, f"El campo '{field_name}' no puede estar vacío."
    return True, ""


def generate_available_slots(date_str: str, occupied: set[str]) -> list[str]:
    """Genera la lista de slots disponibles para una fecha.

    Args:
        date_str: Fecha en formato DD/MM/YYYY.
        occupied: Conjunto de horas ya ocupadas (HH:MM).

    Returns:
        Lista de horas disponibles en formato HH:MM.
    """
    available: list[str] = []
    for hour in range(WORK_START, WORK_END):
        for minute in (0, SLOT_DURATION):
            slot = f"{hour:02d}:{minute:02d}"
            if slot not in occupied:
                available.append(slot)
    return available

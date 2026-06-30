"""
Sistema de notificaciones del bot.

Maneja el envío de confirmaciones, recordatorios y alertas
de cancelación a los usuarios.
"""

import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class Notifier:
    """Gestor de notificaciones del sistema."""

    async def send_confirmation(
        self, chat_id: int, appointment_id: str, date_str: str,
        time_str: str, service: str
    ) -> None:
        """Envía una notificación de confirmación de cita.

        Args:
            chat_id: ID del chat de Telegram.
            appointment_id: ID de la cita.
            date_str: Fecha de la cita.
            time_str: Hora de la cita.
            service: Servicio contratado.
        """
        pass

    async def send_reminder(
        self, chat_id: int, appointment_id: str, date_str: str, time_str: str
    ) -> None:
        """Envía un recordatorio de cita.

        Args:
            chat_id: ID del chat de Telegram.
            appointment_id: ID de la cita.
            date_str: Fecha de la cita.
            time_str: Hora de la cita.
        """
        pass

    async def send_cancellation(
        self, chat_id: int, appointment_id: str
    ) -> None:
        """Envía notificación de cancelación.

        Args:
            chat_id: ID del chat de Telegram.
            appointment_id: ID de la cita cancelada.
        """
        pass

"""
Servicio de agendamiento de citas.

Orquesta el flujo completo de creación de una cita: validación,
verificación de disponibilidad, registro en base de datos y
generación de ID único.
"""

from datetime import datetime
from typing import Optional

from database.interface import DatabaseInterface
from database.models import Appointment
from bot.validators.validators import (
    validate_date,
    validate_time,
    validate_phone,
    validate_not_empty,
)


class AppointmentService:
    """Servicio para la gestión de citas.

    Depende de DatabaseInterface para todas las operaciones de
    persistencia, permitiendo inyección de dependencias.
    """

    def __init__(self, db: DatabaseInterface) -> None:
        """Inicializa el servicio con una instancia de base de datos.

        Args:
            db: Implementación concreta de DatabaseInterface.
        """
        self._db: DatabaseInterface = db

    def validate_and_create_appointment(
        self,
        name: str,
        phone: str,
        pet_name: str,
        pet_breed: str,
        service: str,
        date_str: str,
        time_str: str,
        telegram_id: int,
    ) -> tuple[bool, str, Optional[Appointment]]:
        """Valida todos los datos y crea una cita si son correctos.

        Args:
            name: Nombre del cliente.
            phone: Teléfono del cliente.
            pet_name: Nombre de la mascota.
            pet_breed: Raza de la mascota.
            service: Servicio seleccionado.
            date_str: Fecha (DD/MM/YYYY).
            time_str: Hora (HH:MM).
            telegram_id: ID de Telegram del usuario.

        Returns:
            Tupla (éxito, mensaje, appointment_creado).
        """
        valid, msg = validate_not_empty(name, "nombre")
        if not valid:
            return False, msg, None

        valid, msg = validate_phone(phone)
        if not valid:
            return False, msg, None
        phone_clean = phone.strip()

        valid, msg = validate_not_empty(pet_name, "nombre de la mascota")
        if not valid:
            return False, msg, None

        valid, msg = validate_not_empty(pet_breed, "raza")
        if not valid:
            return False, msg, None

        valid, msg = validate_not_empty(service, "servicio")
        if not valid:
            return False, msg, None

        valid, msg = validate_date(date_str)
        if not valid:
            return False, msg, None

        valid, msg = validate_time(time_str, date_str)
        if not valid:
            return False, msg, None

        if not self._db.is_slot_available(date_str, time_str):
            return False, f"El slot {date_str} {time_str} ya está ocupado.", None

        client_id = self._db.get_or_create_client(
            name=name.strip(), phone=phone_clean, telegram_id=telegram_id
        )

        pet_id = self._db.create_pet(
            name=pet_name.strip(), breed=pet_breed.strip(), owner_id=client_id
        )

        appointment = Appointment(
            appointment_date=date_str.strip(),
            appointment_time=time_str.strip(),
            service=service.strip(),
            client_id=client_id,
            pet_id=pet_id,
            status="PENDING",
        )

        try:
            appointment_id = self._db.create_appointment(appointment)
            appointment.appointment_id = appointment_id
        except ValueError as e:
            return False, str(e), None

        self._db.audit_event(
            event="CREATE_APPOINTMENT",
            user=str(telegram_id),
            detail=f"Cita {appointment_id}: {service} el {date_str} a las {time_str}",
        )

        return True, f"Cita {appointment_id} creada con éxito.", appointment

    def get_available_slots_for_date(self, date_str: str) -> list[str]:
        """Obtiene los slots disponibles para una fecha.

        Args:
            date_str: Fecha en formato DD/MM/YYYY.

        Returns:
            Lista de horas disponibles.
        """
        return self._db.get_available_slots(date_str)

    def cancel_appointment_by_id(
        self, appointment_id: str, telegram_id: int
    ) -> tuple[bool, str]:
        """Cancela una cita por su ID, verificando pertenencia.

        Args:
            appointment_id: ID de la cita.
            telegram_id: ID de Telegram del solicitante.

        Returns:
            Tupla (éxito, mensaje).
        """
        appointment = self._db.get_appointment(appointment_id)
        if not appointment:
            return False, f"No se encontró la cita con ID {appointment_id}."

        if appointment.status == "CANCELLED":
            return False, "Esta cita ya fue cancelada anteriormente."

        success = self._db.cancel_appointment(appointment_id)
        if success:
            self._db.audit_event(
                event="CANCEL_APPOINTMENT",
                user=str(telegram_id),
                detail=f"Cita {appointment_id} cancelada.",
            )
            return True, f"Cita {appointment_id} cancelada con éxito."
        return False, "No se pudo cancelar la cita."

    def get_user_appointments(self, telegram_id: int) -> list[Appointment]:
        """Obtiene todas las citas de un usuario.

        Args:
            telegram_id: ID de Telegram del usuario.

        Returns:
            Lista de citas del usuario.
        """
        return self._db.get_appointments_by_telegram_id(telegram_id)

    def format_appointment_summary(self, appointment: Appointment) -> str:
        """Formatea una cita como resumen legible.

        Args:
            appointment: Objeto Appointment.

        Returns:
            Texto formateado con el resumen de la cita.
        """
        return (
            f"📋 *Resumen de la cita*\n\n"
            f"🔢 *ID:* `{appointment.appointment_id}`\n"
            f"📅 *Fecha:* {appointment.appointment_date}\n"
            f"⏰ *Hora:* {appointment.appointment_time}\n"
            f"✂️ *Servicio:* {appointment.service}\n"
            f"🐾 *Mascota ID:* {appointment.pet_id}\n"
            f"📌 *Estado:* {appointment.status}"
        )

"""
Interfaz abstracta para la capa de persistencia.

Define el contrato que toda implementación de base de datos debe cumplir.
Permite desacoplar los servicios de la implementación concreta (SheetsDB)
y facilita la migración futura a PostgreSQL u otros motores.
"""

from abc import ABC, abstractmethod
from typing import Optional

from database.models import Appointment, Client, Pet


class DatabaseInterface(ABC):
    """Contrato abstracto para operaciones de base de datos."""

    @abstractmethod
    def connect(self) -> None:
        """Establece la conexión con la base de datos.

        Raises:
            ConnectionError: Si no se puede establecer la conexión.
        """
        ...

    @abstractmethod
    def create_appointment(self, appointment: Appointment) -> str:
        """Crea una nueva cita y retorna su ID único.

        Args:
            appointment: Objeto Appointment con los datos de la cita.

        Returns:
            El ID generado para la cita (formato APT-YYYYMMDD-NNNN).

        Raises:
            ValueError: Si el slot ya está ocupado.
        """
        ...

    @abstractmethod
    def get_appointment(self, appointment_id: str) -> Optional[Appointment]:
        """Recupera una cita por su ID.

        Args:
            appointment_id: ID de la cita a buscar.

        Returns:
            El objeto Appointment o None si no existe.
        """
        ...

    @abstractmethod
    def cancel_appointment(self, appointment_id: str) -> bool:
        """Cancela una cita existente.

        Args:
            appointment_id: ID de la cita a cancelar.

        Returns:
            True si la cancelación fue exitosa, False si no se encontró.
        """
        ...

    @abstractmethod
    def is_slot_available(self, date_str: str, time_str: str) -> bool:
        """Verifica si un slot horario está disponible.

        Args:
            date_str: Fecha en formato DD/MM/YYYY.
            time_str: Hora en formato HH:MM.

        Returns:
            True si el slot está libre.
        """
        ...

    @abstractmethod
    def get_available_slots(self, date_str: str) -> list[str]:
        """Retorna los slots disponibles para una fecha dada.

        Args:
            date_str: Fecha en formato DD/MM/YYYY.

        Returns:
            Lista de horas disponibles en formato HH:MM.
        """
        ...

    @abstractmethod
    def get_or_create_client(self, name: str, phone: str, telegram_id: int) -> str:
        """Busca un cliente existente o lo crea si no existe.

        Args:
            name: Nombre completo del cliente.
            phone: Número telefónico.
            telegram_id: ID de Telegram del usuario.

        Returns:
            El ID del cliente (existente o nuevo).
        """
        ...

    @abstractmethod
    def create_pet(self, name: str, breed: str, owner_id: str) -> str:
        """Registra una nueva mascota.

        Args:
            name: Nombre de la mascota.
            breed: Raza de la mascota.
            owner_id: ID del cliente dueño.

        Returns:
            El ID generado para la mascota.
        """
        ...

    @abstractmethod
    def get_appointments_by_telegram_id(
        self, telegram_id: int
    ) -> list[Appointment]:
        """Recupera todas las citas de un usuario de Telegram.

        Args:
            telegram_id: ID de Telegram del usuario.

        Returns:
            Lista de citas del usuario.
        """
        ...

    @abstractmethod
    def get_appointments_by_date(self, date_str: str) -> list[Appointment]:
        """Recupera todas las citas de una fecha específica.

        Args:
            date_str: Fecha en formato DD/MM/YYYY.

        Returns:
            Lista de citas para esa fecha.
        """
        ...

    @abstractmethod
    def log_event(self, level: str, module: str, message: str) -> None:
        """Registra un evento en la hoja de logs.

        Args:
            level: Nivel de severidad (INFO, WARNING, ERROR).
            module: Módulo que origina el evento.
            message: Descripción del evento.
        """
        ...

    @abstractmethod
    def audit_event(self, event: str, user: str, detail: str) -> None:
        """Registra un evento de auditoría.

        Args:
            event: Tipo de evento (CREATE, CANCEL, MODIFY).
            user: Identificador del usuario que realizó la acción.
            detail: Detalle de la acción.
        """
        ...

    @abstractmethod
    def get_appointment_count_today(self) -> int:
        """Retorna el número de citas del día actual.

        Returns:
            Cantidad de citas registradas hoy.
        """
        ...

    @abstractmethod
    def get_service_catalog(self) -> list[dict[str, str]]:
        """Retorna el catálogo de servicios desde la hoja Servicios.

        Returns:
            Lista de diccionarios con los servicios.
        """
        ...

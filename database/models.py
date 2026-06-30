"""
Modelos de datos del sistema de agendamiento.

Define las entidades principales: Client, Pet, Appointment y Service
utilizando dataclasses para garantizar tipado estricto.
"""

from dataclasses import dataclass, field
from datetime import date, time
from typing import Optional


@dataclass
class Client:
    """Representa un cliente (dueño de mascota).

    Attributes:
        client_id: Identificador único del cliente.
        name: Nombre completo del cliente.
        phone: Número telefónico validado.
        telegram_id: ID de usuario de Telegram.
    """

    client_id: str = ""
    name: str = ""
    phone: str = ""
    telegram_id: int = 0


@dataclass
class Pet:
    """Representa una mascota registrada.

    Attributes:
        pet_id: Identificador único de la mascota.
        name: Nombre de la mascota.
        breed: Raza de la mascota.
        owner_id: ID del cliente dueño.
    """

    pet_id: str = ""
    name: str = ""
    breed: str = ""
    owner_id: str = ""


@dataclass
class Appointment:
    """Representa una cita agendada.

    Attributes:
        appointment_id: Identificador único (formato APT-YYYYMMDD-NNNN).
        appointment_date: Fecha de la cita.
        appointment_time: Hora de la cita.
        service: Nombre del servicio contratado.
        client_id: ID del cliente que agenda.
        pet_id: ID de la mascota.
        status: Estado de la cita (PENDING, CONFIRMED, CANCELLED, COMPLETED).
    """

    appointment_id: str = ""
    appointment_date: str = ""
    appointment_time: str = ""
    service: str = ""
    client_id: str = ""
    pet_id: str = ""
    status: str = "PENDING"


@dataclass
class Service:
    """Representa un servicio del catálogo.

    Attributes:
        service_id: Identificador único del servicio.
        name: Nombre del servicio.
        duration_min: Duración estimada en minutos.
        price: Precio del servicio.
        active: Indica si el servicio está disponible.
    """

    service_id: str = ""
    name: str = ""
    duration_min: int = 30
    price: float = 0.0
    active: bool = True

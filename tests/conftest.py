"""
Fixtures compartidas para la suite de pruebas.

Proporciona un MockDatabaseInterface que implementa todos
los métodos abstractos sin depender de Google Sheets.
"""

from typing import Optional

import pytest

from database.interface import DatabaseInterface
from database.models import Appointment, Client, Pet
from services.appointment_service import AppointmentService
from services.client_service import ClientService
from services.admin_service import AdminService


class MockDatabase(DatabaseInterface):
    """Implementación mock de DatabaseInterface para pruebas.

    Almacena todos los datos en memoria usando diccionarios,
    permitiendo pruebas unitarias rápidas sin conexión externa.
    """

    def __init__(self) -> None:
        """Inicializa las estructuras en memoria."""
        self.clients: dict[str, dict[str, str]] = {}
        self.pets: dict[str, dict[str, str]] = {}
        self.appointments: dict[str, Appointment] = {}
        self._client_counter: int = 0
        self._pet_counter: int = 0
        self._apt_counter: int = 0
        self._logs: list[tuple[str, str, str]] = []
        self._audits: list[tuple[str, str, str]] = []

    def connect(self) -> None:
        pass

    def create_appointment(self, appointment: Appointment) -> str:
        if not self.is_slot_available(
            appointment.appointment_date, appointment.appointment_time
        ):
            raise ValueError("Slot ocupado")
        self._apt_counter += 1
        appointment_id = f"APT-TEST-{self._apt_counter:04d}"
        appointment.appointment_id = appointment_id
        appointment.status = "CONFIRMED"
        self.appointments[appointment_id] = appointment
        return appointment_id

    def get_appointment(self, appointment_id: str) -> Optional[Appointment]:
        return self.appointments.get(appointment_id)

    def cancel_appointment(self, appointment_id: str) -> bool:
        apt = self.appointments.get(appointment_id)
        if apt:
            apt.status = "CANCELLED"
            return True
        return False

    def is_slot_available(self, date_str: str, time_str: str) -> bool:
        for apt in self.appointments.values():
            if (
                apt.appointment_date == date_str
                and apt.appointment_time == time_str
                and apt.status != "CANCELLED"
            ):
                return False
        return True

    def get_available_slots(self, date_str: str) -> list[str]:
        occupied = {
            apt.appointment_time
            for apt in self.appointments.values()
            if apt.appointment_date == date_str and apt.status != "CANCELLED"
        }
        all_slots = []
        for h in range(8, 18):
            for m in (0, 30):
                slot = f"{h:02d}:{m:02d}"
                if slot not in occupied:
                    all_slots.append(slot)
        return all_slots

    def get_or_create_client(
        self, name: str, phone: str, telegram_id: int
    ) -> str:
        for cid, data in self.clients.items():
            if data.get("telegram_id") == str(telegram_id):
                return cid
        self._client_counter += 1
        client_id = f"CLT-{self._client_counter:04d}"
        self.clients[client_id] = {
            "name": name,
            "phone": phone,
            "telegram_id": str(telegram_id),
        }
        return client_id

    def create_pet(self, name: str, breed: str, owner_id: str) -> str:
        self._pet_counter += 1
        pet_id = f"PET-{self._pet_counter:04d}"
        self.pets[pet_id] = {"name": name, "breed": breed, "owner_id": owner_id}
        return pet_id

    def get_appointments_by_telegram_id(
        self, telegram_id: int
    ) -> list[Appointment]:
        client_id = None
        for cid, data in self.clients.items():
            if data.get("telegram_id") == str(telegram_id):
                client_id = cid
                break
        if not client_id:
            return []
        return [
            apt
            for apt in self.appointments.values()
            if apt.client_id == client_id
        ]

    def get_appointments_by_date(self, date_str: str) -> list[Appointment]:
        return [
            apt
            for apt in self.appointments.values()
            if apt.appointment_date == date_str
        ]

    def log_event(self, level: str, module: str, message: str) -> None:
        self._logs.append((level, module, message))

    def audit_event(self, event: str, user: str, detail: str) -> None:
        self._audits.append((event, user, detail))

    def get_appointment_count_today(self) -> int:
        return len(self.appointments)

    def get_service_catalog(self) -> list[dict[str, str]]:
        return [
            {"ID": "1", "Nombre": srv, "Duración_min": "30", "Precio": "0", "Activo": "TRUE"}
            for srv in ["Baño completo", "Corte de pelo"]
        ]

    def get_client_name(self, client_id: str) -> str:
        return self.clients.get(client_id, {}).get("name", client_id)

    def get_pet_name(self, pet_id: str) -> str:
        return self.pets.get(pet_id, {}).get("name", pet_id)


@pytest.fixture
def mock_db() -> MockDatabase:
    """Fixture que retorna una base de datos mock fresca."""
    return MockDatabase()


@pytest.fixture
def appointment_service(mock_db: MockDatabase) -> AppointmentService:
    """Fixture que retorna un AppointmentService con mock DB."""
    return AppointmentService(mock_db)


@pytest.fixture
def client_service(mock_db: MockDatabase) -> ClientService:
    """Fixture que retorna un ClientService con mock DB."""
    return ClientService(mock_db)


@pytest.fixture
def admin_service(mock_db: MockDatabase) -> AdminService:
    """Fixture que retorna un AdminService con mock DB."""
    return AdminService(mock_db)

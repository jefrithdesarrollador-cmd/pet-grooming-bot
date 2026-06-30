"""
Configuración centralizada del sistema de agendamiento.

Carga variables de entorno desde .env y define todas las constantes
globales del sistema: horarios, servicios, estados de citas, etc.
"""

import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
GOOGLE_CREDENTIALS: str = os.getenv(
    "GOOGLE_CREDENTIALS", "config/credentials/credentials.json"
)
SPREADSHEET_ID: str = os.getenv("SPREADSHEET_ID", "")

WORK_START: int = 8
WORK_END: int = 18
SLOT_DURATION: int = 30

SERVICES: list[str] = [
    "Baño completo",
    "Corte de pelo",
    "Corte de uñas",
    "Limpieza dental",
    "Paquete completo",
]

APPOINTMENT_STATUS: dict[str, str] = {
    "PENDING": "Pendiente",
    "CONFIRMED": "Confirmada",
    "CANCELLED": "Cancelada",
    "COMPLETED": "Completada",
}

SHEET_NAMES: dict[str, str] = {
    "CLIENTS": "Clientes",
    "PETS": "Mascotas",
    "APPOINTMENTS": "Citas",
    "SERVICES": "Servicios",
    "AUDIT": "Auditoría",
    "LOGS": "Logs",
}

ADMIN_IDS: list[int] = []

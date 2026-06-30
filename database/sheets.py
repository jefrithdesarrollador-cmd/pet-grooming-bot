"""
Implementación concreta de DatabaseInterface usando Google Sheets.

Utiliza gspread para comunicarse con Google Sheets API y gestionar
las 6 hojas del sistema: Clientes, Mascotas, Citas, Servicios,
Auditoría y Logs.
"""

from datetime import datetime
from typing import Optional

import gspread
from google.oauth2.service_account import Credentials

from config.settings import (
    GOOGLE_CREDENTIALS,
    SPREADSHEET_ID,
    SHEET_NAMES,
)
from database.interface import DatabaseInterface
from database.models import Appointment, Client, Pet


class SheetsDB(DatabaseInterface):
    """Implementación de persistencia en Google Sheets."""

    def __init__(self) -> None:
        """Inicializa la conexión con Google Sheets."""
        self._client: gspread.Client | None = None
        self._spreadsheet: gspread.Spreadsheet | None = None

    def connect(self) -> None:
        """Establece la conexión con Google Sheets y verifica las hojas.

        Raises:
            FileNotFoundError: Si el archivo de credenciales no existe.
            ConnectionError: Si no se puede conectar a Google Sheets.
        """
        try:
            credentials = Credentials.from_service_account_file(
                GOOGLE_CREDENTIALS,
                scopes=[
                    "https://www.googleapis.com/auth/spreadsheets",
                    "https://www.googleapis.com/auth/drive.file",
                ],
            )
            self._client = gspread.authorize(credentials)
            self._spreadsheet = self._client.open_by_key(SPREADSHEET_ID)
            self._ensure_sheets_exist()
        except FileNotFoundError:
            raise FileNotFoundError(
                f"Archivo de credenciales no encontrado: {GOOGLE_CREDENTIALS}"
            )
        except Exception as e:
            raise ConnectionError(f"Error al conectar con Google Sheets: {e}")

    def _ensure_sheets_exist(self) -> None:
        """Crea las hojas necesarias si no existen."""
        existing_sheets = [
            ws.title for ws in self._spreadsheet.worksheets()
        ]
        for key, name in SHEET_NAMES.items():
            if name not in existing_sheets:
                self._spreadsheet.add_worksheet(title=name, rows=1000, cols=20)
                self._initialize_sheet(name)

    def _initialize_sheet(self, sheet_name: str) -> None:
        """Inicializa la cabecera de una hoja nueva.

        Args:
            sheet_name: Nombre de la hoja a inicializar.
        """
        headers: dict[str, list[list[str]]] = {
            SHEET_NAMES["CLIENTS"]: [["ID", "Nombre", "Teléfono", "TelegramID"]],
            SHEET_NAMES["PETS"]: [["ID", "Nombre", "Raza", "DueñoID"]],
            SHEET_NAMES["APPOINTMENTS"]: [
                ["ID", "Fecha", "Hora", "Servicio", "ClienteID", "MascotaID", "Estado"]
            ],
            SHEET_NAMES["SERVICES"]: [
                ["ID", "Nombre", "Duración_min", "Precio", "Activo"]
            ],
            SHEET_NAMES["AUDIT"]: [["Timestamp", "Evento", "Usuario", "Detalle"]],
            SHEET_NAMES["LOGS"]: [["Timestamp", "Nivel", "Módulo", "Mensaje"]],
        }
        if sheet_name in headers:
            ws = self._spreadsheet.worksheet(sheet_name)
            ws.update(values=headers[sheet_name], range_name="A1")

    def _get_worksheet(self, sheet_name: str) -> gspread.Worksheet:
        """Obtiene una hoja de trabajo por nombre.

        Args:
            sheet_name: Nombre de la hoja.

        Returns:
            El objeto Worksheet.
        """
        return self._spreadsheet.worksheet(sheet_name)

    def _get_next_row(self, sheet_name: str) -> int:
        """Obtiene el número de la siguiente fila vacía en una hoja.

        Args:
            sheet_name: Nombre de la hoja.

        Returns:
            Número de fila (1-indexed) de la primera fila vacía.
        """
        ws = self._get_worksheet(sheet_name)
        col_a = ws.col_values(1)
        return len(col_a) + 1

    def _generate_client_id(self) -> str:
        """Genera un ID único para un cliente.

        Returns:
            ID en formato CLT-NNNN.
        """
        ws = self._get_worksheet(SHEET_NAMES["CLIENTS"])
        all_ids = ws.col_values(1)[1:]
        count = len(all_ids) + 1
        return f"CLT-{count:04d}"

    def _generate_pet_id(self) -> str:
        """Genera un ID único para una mascota.

        Returns:
            ID en formato PET-NNNN.
        """
        ws = self._get_worksheet(SHEET_NAMES["PETS"])
        all_ids = ws.col_values(1)[1:]
        count = len(all_ids) + 1
        return f"PET-{count:04d}"

    def _generate_appointment_id(self) -> str:
        """Genera un ID único para una cita.

        Returns:
            ID en formato APT-YYYYMMDD-NNNN.
        """
        today = datetime.now().strftime("%Y%m%d")
        count = self.get_appointment_count_today() + 1
        return f"APT-{today}-{count:04d}"

    # ── Implementación de DatabaseInterface ──────────────────────────

    def create_appointment(self, appointment: Appointment) -> str:
        """Crea una nueva cita y retorna su ID único.

        Args:
            appointment: Objeto Appointment con los datos de la cita.

        Returns:
            El ID generado para la cita.

        Raises:
            ValueError: Si el slot ya está ocupado.
        """
        if not self.is_slot_available(
            appointment.appointment_date, appointment.appointment_time
        ):
            raise ValueError(
                f"Slot ocupado: {appointment.appointment_date} "
                f"{appointment.appointment_time}"
            )

        appointment_id = self._generate_appointment_id()
        appointment.appointment_id = appointment_id
        appointment.status = "CONFIRMED"

        ws = self._get_worksheet(SHEET_NAMES["APPOINTMENTS"])
        next_row = self._get_next_row(SHEET_NAMES["APPOINTMENTS"])
        ws.update(
            values=[
                [
                    appointment.appointment_id,
                    appointment.appointment_date,
                    appointment.appointment_time,
                    appointment.service,
                    appointment.client_id,
                    appointment.pet_id,
                    appointment.status,
                ]
            ],
            range_name=f"A{next_row}",
        )
        return appointment_id

    def get_appointment(self, appointment_id: str) -> Optional[Appointment]:
        """Recupera una cita por su ID.

        Args:
            appointment_id: ID de la cita a buscar.

        Returns:
            El objeto Appointment o None si no existe.
        """
        ws = self._get_worksheet(SHEET_NAMES["APPOINTMENTS"])
        all_rows = ws.get_all_values()[1:]
        for row in all_rows:
            if row and row[0] == appointment_id:
                return Appointment(
                    appointment_id=row[0],
                    appointment_date=row[1],
                    appointment_time=row[2],
                    service=row[3],
                    client_id=row[4],
                    pet_id=row[5],
                    status=row[6],
                )
        return None

    def cancel_appointment(self, appointment_id: str) -> bool:
        """Cancela una cita existente.

        Args:
            appointment_id: ID de la cita a cancelar.

        Returns:
            True si la cancelación fue exitosa.
        """
        ws = self._get_worksheet(SHEET_NAMES["APPOINTMENTS"])
        all_rows = ws.get_all_values()
        for idx, row in enumerate(all_rows):
            if row and row[0] == appointment_id:
                row_idx = idx + 1
                ws.update(
                    values=[["CANCELLED"]],
                    range_name=f"G{row_idx}",
                )
                return True
        return False

    def is_slot_available(self, date_str: str, time_str: str) -> bool:
        """Verifica si un slot horario está disponible.

        Args:
            date_str: Fecha en formato DD/MM/YYYY.
            time_str: Hora en formato HH:MM.

        Returns:
            True si el slot está libre.
        """
        ws = self._get_worksheet(SHEET_NAMES["APPOINTMENTS"])
        all_rows = ws.get_all_values()[1:]
        for row in all_rows:
            if (
                len(row) >= 7
                and row[1] == date_str
                and row[2] == time_str
                and row[6] != "CANCELLED"
            ):
                return False
        return True

    def get_available_slots(self, date_str: str) -> list[str]:
        """Retorna los slots disponibles para una fecha dada.

        Args:
            date_str: Fecha en formato DD/MM/YYYY.

        Returns:
            Lista de horas disponibles en formato HH:MM.
        """
        from config.settings import WORK_START, WORK_END, SLOT_DURATION

        occupied: set[str] = set()
        ws = self._get_worksheet(SHEET_NAMES["APPOINTMENTS"])
        all_rows = ws.get_all_values()[1:]
        for row in all_rows:
            if (
                len(row) >= 7
                and row[1] == date_str
                and row[6] != "CANCELLED"
            ):
                occupied.add(row[2])

        available: list[str] = []
        for hour in range(WORK_START, WORK_END):
            for minute in (0, SLOT_DURATION):
                if hour == WORK_END - 1 and minute == SLOT_DURATION:
                    break
                slot = f"{hour:02d}:{minute:02d}"
                if slot not in occupied:
                    available.append(slot)
        return available

    def get_or_create_client(
        self, name: str, phone: str, telegram_id: int
    ) -> str:
        """Busca un cliente por Telegram ID o lo crea si no existe.

        Args:
            name: Nombre completo del cliente.
            phone: Número telefónico.
            telegram_id: ID de Telegram del usuario.

        Returns:
            El ID del cliente.
        """
        ws = self._get_worksheet(SHEET_NAMES["CLIENTS"])
        all_rows = ws.get_all_values()[1:]
        for row in all_rows:
            if len(row) >= 4 and row[3] == str(telegram_id):
                return row[0]

        client_id = self._generate_client_id()
        next_row = self._get_next_row(SHEET_NAMES["CLIENTS"])
        ws.update(
            values=[[client_id, name, phone, str(telegram_id)]],
            range_name=f"A{next_row}",
        )
        return client_id

    def create_pet(self, name: str, breed: str, owner_id: str) -> str:
        """Registra una nueva mascota.

        Args:
            name: Nombre de la mascota.
            breed: Raza de la mascota.
            owner_id: ID del cliente dueño.

        Returns:
            El ID generado para la mascota.
        """
        pet_id = self._generate_pet_id()
        ws = self._get_worksheet(SHEET_NAMES["PETS"])
        next_row = self._get_next_row(SHEET_NAMES["PETS"])
        ws.update(
            values=[[pet_id, name, breed, owner_id]],
            range_name=f"A{next_row}",
        )
        return pet_id

    def get_appointments_by_telegram_id(
        self, telegram_id: int
    ) -> list[Appointment]:
        """Recupera todas las citas de un usuario de Telegram.

        Args:
            telegram_id: ID de Telegram del usuario.

        Returns:
            Lista de citas del usuario.
        """
        client_id: str | None = None
        clients_ws = self._get_worksheet(SHEET_NAMES["CLIENTS"])
        for row in clients_ws.get_all_values()[1:]:
            if len(row) >= 4 and row[3] == str(telegram_id):
                client_id = row[0]
                break

        if not client_id:
            return []

        appointments: list[Appointment] = []
        apt_ws = self._get_worksheet(SHEET_NAMES["APPOINTMENTS"])
        for row in apt_ws.get_all_values()[1:]:
            if len(row) >= 7 and (row[4] == client_id or row[4] == str(telegram_id)):
                appointments.append(
                    Appointment(
                        appointment_id=row[0],
                        appointment_date=row[1],
                        appointment_time=row[2],
                        service=row[3],
                        client_id=row[4],
                        pet_id=row[5],
                        status=row[6],
                    )
                )
        return appointments

    def get_appointments_by_date(self, date_str: str) -> list[Appointment]:
        """Recupera todas las citas de una fecha específica.

        Args:
            date_str: Fecha en formato DD/MM/YYYY.

        Returns:
            Lista de citas para esa fecha.
        """
        appointments: list[Appointment] = []
        ws = self._get_worksheet(SHEET_NAMES["APPOINTMENTS"])
        for row in ws.get_all_values()[1:]:
            if len(row) >= 7 and row[1] == date_str:
                appointments.append(
                    Appointment(
                        appointment_id=row[0],
                        appointment_date=row[1],
                        appointment_time=row[2],
                        service=row[3],
                        client_id=row[4],
                        pet_id=row[5],
                        status=row[6],
                    )
                )
        return appointments

    def log_event(self, level: str, module: str, message: str) -> None:
        """Registra un evento en la hoja de logs.

        Args:
            level: Nivel de severidad.
            module: Módulo que origina el evento.
            message: Descripción del evento.
        """
        try:
            ws = self._get_worksheet(SHEET_NAMES["LOGS"])
            next_row = self._get_next_row(SHEET_NAMES["LOGS"])
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ws.update(
                values=[[timestamp, level, module, message]],
                range_name=f"A{next_row}",
            )
        except Exception:
            pass

    def audit_event(self, event: str, user: str, detail: str) -> None:
        """Registra un evento de auditoría.

        Args:
            event: Tipo de evento.
            user: Identificador del usuario.
            detail: Detalle de la acción.
        """
        try:
            ws = self._get_worksheet(SHEET_NAMES["AUDIT"])
            next_row = self._get_next_row(SHEET_NAMES["AUDIT"])
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ws.update(
                values=[[timestamp, event, user, detail]],
                range_name=f"A{next_row}",
            )
        except Exception:
            pass

    def get_appointment_count_today(self) -> int:
        """Retorna el número de citas del día actual.

        Returns:
            Cantidad de citas registradas hoy.
        """
        today = datetime.now().strftime("%d/%m/%Y")
        ws = self._get_worksheet(SHEET_NAMES["APPOINTMENTS"])
        count = 0
        for row in ws.get_all_values()[1:]:
            if len(row) >= 7 and row[1] == today:
                count += 1
        return count

    def get_service_catalog(self) -> list[dict[str, str]]:
        """Retorna el catálogo de servicios desde la hoja Servicios.

        Returns:
            Lista de diccionarios con los servicios activos.
        """
        services: list[dict[str, str]] = []
        ws = self._get_worksheet(SHEET_NAMES["SERVICES"])
        rows = ws.get_all_values()[1:]
        if not rows or (len(rows) == 1 and not any(rows[0])):
            from config.settings import SERVICES

            for idx, name in enumerate(SERVICES, 1):
                services.append({
                    "ID": str(idx),
                    "Nombre": name,
                    "Duración_min": "30",
                    "Precio": "0",
                    "Activo": "TRUE",
                })
            return services

        for row in rows:
            if len(row) >= 5 and row[4].upper() in ("TRUE", "1", "SÍ", "SI", "YES"):
                services.append({
                    "ID": row[0],
                    "Nombre": row[1],
                    "Duración_min": row[2],
                    "Precio": row[3],
                    "Activo": row[4],
                })
        return services

    def get_client_name(self, client_id: str) -> str:
        """Obtiene el nombre de un cliente por su ID.

        Args:
            client_id: ID del cliente.

        Returns:
            Nombre del cliente o cadena vacía.
        """
        ws = self._get_worksheet(SHEET_NAMES["CLIENTS"])
        for row in ws.get_all_values()[1:]:
            if row and row[0] == client_id:
                return row[1] if len(row) > 1 else ""
        return ""

    def get_pet_name(self, pet_id: str) -> str:
        """Obtiene el nombre de una mascota por su ID.

        Args:
            pet_id: ID de la mascota.

        Returns:
            Nombre de la mascota o cadena vacía.
        """
        ws = self._get_worksheet(SHEET_NAMES["PETS"])
        for row in ws.get_all_values()[1:]:
            if row and row[0] == pet_id:
                return row[1] if len(row) > 1 else ""
        return ""

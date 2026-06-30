"""
Servicio de administración.

Proporciona funcionalidades restringidas al administrador:
estadísticas, reportes del día y consulta de citas.
"""

from collections import Counter
from datetime import datetime

from database.interface import DatabaseInterface
from database.models import Appointment
from config.settings import APPOINTMENT_STATUS


class AdminService:
    """Servicio para funcionalidades administrativas."""

    def __init__(self, db: DatabaseInterface) -> None:
        """Inicializa el servicio.

        Args:
            db: Implementación concreta de DatabaseInterface.
        """
        self._db: DatabaseInterface = db

    def get_today_appointments(self) -> list[Appointment]:
        """Obtiene las citas del día actual.

        Returns:
            Lista de citas de hoy.
        """
        today = datetime.now().strftime("%d/%m/%Y")
        return self._db.get_appointments_by_date(today)

    def format_today_report(self) -> str:
        """Genera un reporte de las citas del día.

        Returns:
            Texto formateado con el reporte.
        """
        appointments = self.get_today_appointments()
        if not appointments:
            return "📅 No hay citas agendadas para hoy."

        lines: list[str] = [f"📅 *Citas del día {datetime.now().strftime('%d/%m/%Y')}*"]
        lines.append(f"Total: {len(appointments)}\n")

        for apt in sorted(appointments, key=lambda a: a.appointment_time):
            status_emoji = "✅" if apt.status == "CONFIRMED" else "❌"
            lines.append(
                f"{status_emoji} {apt.appointment_time} — {apt.service} "
                f"({apt.appointment_id})"
            )

        return "\n".join(lines)

    def get_statistics(self) -> str:
        """Genera estadísticas generales del sistema.

        Returns:
            Texto formateado con estadísticas.
        """
        today = datetime.now().strftime("%d/%m/%Y")
        today_appts = self._db.get_appointments_by_date(today)

        services_count: Counter[str] = Counter()
        status_count: Counter[str] = Counter()

        for apt in today_appts:
            services_count[apt.service] += 1
            status_count[apt.status] += 1

        lines: list[str] = ["📊 *Estadísticas del sistema*\n"]
        lines.append(f"📅 Citas hoy: {len(today_appts)}")

        if today_appts:
            lines.append("\n*Por servicio:*")
            for srv, count in services_count.most_common():
                lines.append(f"  ✂️ {srv}: {count}")

            lines.append("\n*Por estado:*")
            for st, count in status_count.items():
                label = APPOINTMENT_STATUS.get(st, st)
                lines.append(f"  📌 {label}: {count}")

        return "\n".join(lines)

    def is_admin(self, telegram_id: int) -> bool:
        """Verifica si un usuario es administrador.

        Args:
            telegram_id: ID de Telegram a verificar.

        Returns:
            True si el usuario está en ADMIN_IDS.
        """
        from config.settings import ADMIN_IDS

        return telegram_id in ADMIN_IDS

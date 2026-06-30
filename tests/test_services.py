"""
Pruebas unitarias para la capa de servicios.

Verifica la lógica de negocio de AppointmentService, ClientService
y AdminService usando la base de datos mock.
"""


class TestAppointmentService:
    """Pruebas para AppointmentService."""

    def test_validate_and_create_success(self, appointment_service) -> None:
        """Debe crear una cita exitosamente con datos válidos."""
        success, msg, appointment = appointment_service.validate_and_create_appointment(
            name="Juan Pérez",
            phone="04141234567",
            pet_name="Firulais",
            pet_breed="Labrador",
            service="Baño completo",
            date_str="15/07/2026",
            time_str="10:00",
            telegram_id=12345,
        )
        assert success is True
        assert appointment is not None
        assert appointment.appointment_id.startswith("APT-TEST-")
        assert "éxito" in msg.lower() or "creada" in msg.lower()

    def test_validate_empty_name(self, appointment_service) -> None:
        """Un nombre vacío debe ser rechazado."""
        success, msg, apt = appointment_service.validate_and_create_appointment(
            name="",
            phone="04141234567",
            pet_name="Firulais",
            pet_breed="Labrador",
            service="Baño completo",
            date_str="15/07/2026",
            time_str="10:00",
            telegram_id=12345,
        )
        assert success is False
        assert apt is None

    def test_validate_invalid_phone(self, appointment_service) -> None:
        """Un teléfono inválido debe ser rechazado."""
        success, msg, apt = appointment_service.validate_and_create_appointment(
            name="Juan",
            phone="abc",
            pet_name="Firulais",
            pet_breed="Labrador",
            service="Baño completo",
            date_str="15/07/2026",
            time_str="10:00",
            telegram_id=12345,
        )
        assert success is False
        assert "teléfono" in msg.lower()

    def test_validate_empty_pet_name(self, appointment_service) -> None:
        """Nombre de mascota vacío debe ser rechazado."""
        success, msg, apt = appointment_service.validate_and_create_appointment(
            name="Juan",
            phone="04141234567",
            pet_name="",
            pet_breed="Labrador",
            service="Baño completo",
            date_str="15/07/2026",
            time_str="10:00",
            telegram_id=12345,
        )
        assert success is False

    def test_duplicate_appointment_rejected(self, appointment_service) -> None:
        """No debe permitir agendar en un slot ya ocupado."""
        appointment_service.validate_and_create_appointment(
            name="Juan",
            phone="04141234567",
            pet_name="Firulais",
            pet_breed="Labrador",
            service="Baño completo",
            date_str="15/07/2026",
            time_str="10:00",
            telegram_id=12345,
        )
        success, msg, apt = appointment_service.validate_and_create_appointment(
            name="María",
            phone="04149876543",
            pet_name="Max",
            pet_breed="Poodle",
            service="Corte de pelo",
            date_str="15/07/2026",
            time_str="10:00",
            telegram_id=67890,
        )
        assert success is False
        assert "ocupado" in msg.lower()

    def test_cancel_existing_appointment(self, appointment_service) -> None:
        """Debe cancelar una cita existente."""
        _, _, apt = appointment_service.validate_and_create_appointment(
            name="Juan",
            phone="04141234567",
            pet_name="Firulais",
            pet_breed="Labrador",
            service="Baño completo",
            date_str="15/07/2026",
            time_str="10:00",
            telegram_id=12345,
        )
        success, msg = appointment_service.cancel_appointment_by_id(
            apt.appointment_id, 12345
        )
        assert success is True
        assert "cancelada" in msg.lower()

    def test_cancel_nonexistent_appointment(self, appointment_service) -> None:
        """Cancelar una cita inexistente debe fallar."""
        success, msg = appointment_service.cancel_appointment_by_id(
            "NOEXISTE", 12345
        )
        assert success is False

    def test_get_user_appointments(self, appointment_service) -> None:
        """Debe retornar solo las citas del usuario."""
        appointment_service.validate_and_create_appointment(
            name="Juan",
            phone="04141234567",
            pet_name="Firulais",
            pet_breed="Labrador",
            service="Baño completo",
            date_str="15/07/2026",
            time_str="10:00",
            telegram_id=12345,
        )
        appointment_service.validate_and_create_appointment(
            name="María",
            phone="04149876543",
            pet_name="Max",
            pet_breed="Poodle",
            service="Corte de pelo",
            date_str="16/07/2026",
            time_str="11:00",
            telegram_id=67890,
        )
        user_appts = appointment_service.get_user_appointments(12345)
        assert len(user_appts) == 1

    def test_format_appointment_summary(self, appointment_service) -> None:
        """El resumen debe contener la información clave."""
        _, _, apt = appointment_service.validate_and_create_appointment(
            name="Juan",
            phone="04141234567",
            pet_name="Firulais",
            pet_breed="Labrador",
            service="Baño completo",
            date_str="15/07/2026",
            time_str="10:00",
            telegram_id=12345,
        )
        summary = appointment_service.format_appointment_summary(apt)
        assert apt.appointment_id in summary
        assert "15/07/2026" in summary
        assert "10:00" in summary
        assert "Baño completo" in summary


class TestClientService:
    """Pruebas para ClientService."""

    def test_get_or_register_new_client(self, client_service) -> None:
        """Debe registrar un cliente nuevo."""
        cid = client_service.get_or_register_client(
            "Juan", "04141234567", 12345
        )
        assert cid.startswith("CLT-")

    def test_same_telegram_id_returns_same_client(self, client_service) -> None:
        """El mismo Telegram ID debe retornar el mismo cliente."""
        cid1 = client_service.get_or_register_client("Juan", "04141234567", 12345)
        cid2 = client_service.get_or_register_client("Juan Pérez", "04149876543", 12345)
        assert cid1 == cid2


class TestAdminService:
    """Pruebas para AdminService."""

    def test_get_today_appointments(self, admin_service, mock_db) -> None:
        """Debe retornar citas por fecha."""
        from datetime import datetime

        today = datetime.now().strftime("%d/%m/%Y")
        from database.models import Appointment

        appt = Appointment(
            appointment_date=today,
            appointment_time="10:00",
            service="Baño completo",
        )
        mock_db.create_appointment(appt)
        today_appts = admin_service.get_today_appointments()
        assert len(today_appts) > 0

    def test_format_today_report_empty(self, admin_service) -> None:
        """Reporte vacío debe mostrar mensaje apropiado."""
        report = admin_service.format_today_report()
        assert "no hay citas" in report.lower() or "0" in report

    def test_is_admin_empty_list(self, admin_service) -> None:
        """Con ADMIN_IDS vacío, nadie es admin."""
        assert admin_service.is_admin(99999) is False

    def test_get_statistics(self, admin_service, mock_db) -> None:
        """Debe generar estadísticas sin errores."""
        from datetime import datetime

        today = datetime.now().strftime("%d/%m/%Y")
        from database.models import Appointment

        appt = Appointment(
            appointment_date=today,
            appointment_time="10:00",
            service="Baño completo",
        )
        mock_db.create_appointment(appt)
        stats = admin_service.get_statistics()
        assert "Estadísticas" in stats or "estadísticas" in stats.lower()

"""
Pruebas unitarias para MockDatabase (simulando SheetsDB).

Verifica que la implementación mock cumpla con el contrato
de DatabaseInterface correctamente.
"""

from database.models import Appointment


class TestMockDatabase:
    """Pruebas de la base de datos mock."""

    def test_connect(self, mock_db) -> None:
        """La conexión debe completarse sin errores."""
        mock_db.connect()

    def test_create_appointment(self, mock_db) -> None:
        """Crear una cita debe retornar un ID único."""
        appt = Appointment(
            appointment_date="15/07/2026",
            appointment_time="10:00",
            service="Baño completo",
            client_id="CLT-0001",
            pet_id="PET-0001",
        )
        apt_id = mock_db.create_appointment(appt)
        assert apt_id.startswith("APT-TEST-")
        assert appt.status == "CONFIRMED"

    def test_duplicate_slot_rejected(self, mock_db) -> None:
        """No debe permitir dos citas en el mismo slot."""
        appt1 = Appointment(
            appointment_date="15/07/2026",
            appointment_time="10:00",
            service="Baño completo",
            client_id="CLT-0001",
            pet_id="PET-0001",
        )
        mock_db.create_appointment(appt1)

        appt2 = Appointment(
            appointment_date="15/07/2026",
            appointment_time="10:00",
            service="Corte de pelo",
            client_id="CLT-0002",
            pet_id="PET-0002",
        )
        try:
            mock_db.create_appointment(appt2)
            assert False, "Debería haber lanzado ValueError"
        except ValueError:
            assert True

    def test_cancel_appointment(self, mock_db) -> None:
        """Cancelar una cita debe cambiar su estado."""
        appt = Appointment(
            appointment_date="15/07/2026",
            appointment_time="10:00",
            service="Baño completo",
            client_id="CLT-0001",
            pet_id="PET-0001",
        )
        apt_id = mock_db.create_appointment(appt)
        success = mock_db.cancel_appointment(apt_id)
        assert success is True
        assert mock_db.get_appointment(apt_id).status == "CANCELLED"

    def test_cancel_nonexistent(self, mock_db) -> None:
        """Cancelar una cita inexistente debe retornar False."""
        success = mock_db.cancel_appointment("NOEXISTE")
        assert success is False

    def test_slot_freed_after_cancel(self, mock_db) -> None:
        """Un slot cancelado debe quedar libre para nueva cita."""
        appt1 = Appointment(
            appointment_date="15/07/2026",
            appointment_time="10:00",
            service="Baño completo",
            client_id="CLT-0001",
            pet_id="PET-0001",
        )
        apt_id = mock_db.create_appointment(appt1)
        mock_db.cancel_appointment(apt_id)

        appt2 = Appointment(
            appointment_date="15/07/2026",
            appointment_time="10:00",
            service="Corte de pelo",
            client_id="CLT-0002",
            pet_id="PET-0002",
        )
        apt_id2 = mock_db.create_appointment(appt2)
        assert apt_id2.startswith("APT-TEST-")

    def test_get_available_slots(self, mock_db) -> None:
        """Los slots disponibles deben reflejar las citas creadas."""
        slots_all = mock_db.get_available_slots("15/07/2026")
        assert len(slots_all) == 20

        appt = Appointment(
            appointment_date="15/07/2026",
            appointment_time="10:00",
            service="Baño completo",
            client_id="CLT-0001",
            pet_id="PET-0001",
        )
        mock_db.create_appointment(appt)
        slots_after = mock_db.get_available_slots("15/07/2026")
        assert "10:00" not in slots_after
        assert len(slots_after) == 19

    def test_get_or_create_client_new(self, mock_db) -> None:
        """Un cliente nuevo debe ser creado con ID único."""
        client_id = mock_db.get_or_create_client("Juan", "04141234567", 12345)
        assert client_id.startswith("CLT-")

    def test_get_or_create_client_existing(self, mock_db) -> None:
        """Un cliente existente debe ser recuperado por Telegram ID."""
        cid1 = mock_db.get_or_create_client("Juan", "04141234567", 12345)
        cid2 = mock_db.get_or_create_client("Juan Pérez", "04149876543", 12345)
        assert cid1 == cid2

    def test_create_pet(self, mock_db) -> None:
        """Crear una mascota debe retornar un ID."""
        pet_id = mock_db.create_pet("Firulais", "Labrador", "CLT-0001")
        assert pet_id.startswith("PET-")

    def test_is_slot_available(self, mock_db) -> None:
        """Verificar disponibilidad debe reflejar el estado real."""
        assert mock_db.is_slot_available("15/07/2026", "10:00") is True
        appt = Appointment(
            appointment_date="15/07/2026",
            appointment_time="10:00",
            service="Baño completo",
        )
        mock_db.create_appointment(appt)
        assert mock_db.is_slot_available("15/07/2026", "10:00") is False

    def test_audit_event(self, mock_db) -> None:
        """Los eventos de auditoría deben registrarse."""
        mock_db.audit_event("TEST", "user1", "detail")
        assert len(mock_db._audits) == 1
        assert mock_db._audits[0] == ("TEST", "user1", "detail")

    def test_log_event(self, mock_db) -> None:
        """Los logs deben registrarse correctamente."""
        mock_db.log_event("INFO", "test", "mensaje de prueba")
        assert len(mock_db._logs) == 1

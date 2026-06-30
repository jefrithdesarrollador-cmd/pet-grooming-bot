"""
Pruebas unitarias para el módulo de validadores.

Cubre validación de teléfonos, fechas, horas y campos vacíos.
"""

from datetime import datetime, timedelta

from bot.validators.validators import (
    validate_phone,
    validate_date,
    validate_time,
    validate_not_empty,
    generate_available_slots,
)


class TestPhoneValidation:
    """Pruebas para validate_phone."""

    def test_valid_local_phone(self) -> None:
        """Un teléfono de 11 dígitos debe ser válido."""
        valid, _ = validate_phone("04141234567")
        assert valid is True

    def test_valid_international_phone(self) -> None:
        """Un teléfono con prefijo + debe ser válido."""
        valid, _ = validate_phone("+584141234567")
        assert valid is True

    def test_valid_phone_with_dashes(self) -> None:
        """Un teléfono con guiones debe ser válido tras limpiar."""
        valid, _ = validate_phone("0414-1234567")
        assert valid is True

    def test_invalid_short_phone(self) -> None:
        """Un número demasiado corto debe ser inválido."""
        valid, _ = validate_phone("0414")
        assert valid is False

    def test_invalid_empty_phone(self) -> None:
        """Un teléfono vacío debe ser inválido."""
        valid, _ = validate_phone("")
        assert valid is False

    def test_invalid_letters(self) -> None:
        """Un teléfono con letras debe ser inválido."""
        valid, _ = validate_phone("abc1234567")
        assert valid is False


class TestDateValidation:
    """Pruebas para validate_date."""

    def test_valid_future_date(self) -> None:
        """Una fecha en el futuro debe ser válida."""
        future = (datetime.now() + timedelta(days=5)).strftime("%d/%m/%Y")
        valid, msg = validate_date(future)
        assert valid is True
        assert msg == ""

    def test_past_date(self) -> None:
        """Una fecha pasada debe ser inválida."""
        past = "01/01/2020"
        valid, msg = validate_date(past)
        assert valid is False
        assert "pasada" in msg.lower()

    def test_sunday_date(self) -> None:
        """Un domingo debe ser rechazado."""
        today = datetime.now().date()
        days_until_sunday = (6 - today.weekday()) % 7
        if days_until_sunday == 0:
            days_until_sunday = 7
        sunday = (today + timedelta(days=days_until_sunday)).strftime("%d/%m/%Y")
        valid, msg = validate_date(sunday)
        assert valid is False
        assert "domingo" in msg.lower()

    def test_invalid_format(self) -> None:
        """Un formato incorrecto debe ser rechazado."""
        valid, msg = validate_date("15-07-2026")
        assert valid is False

    def test_today_rejected(self) -> None:
        """La fecha de hoy debe ser rechazada."""
        today = datetime.now().strftime("%d/%m/%Y")
        valid, msg = validate_date(today)
        assert valid is False
        assert "mismo día" in msg.lower()

    def test_beyond_30_days(self) -> None:
        """Más de 30 días debe ser rechazado."""
        far = (datetime.now() + timedelta(days=35)).strftime("%d/%m/%Y")
        valid, msg = validate_date(far)
        assert valid is False
        assert "30" in msg


class TestTimeValidation:
    """Pruebas para validate_time."""

    def test_valid_slot(self) -> None:
        """Un slot dentro del horario debe ser válido."""
        future_date = (datetime.now() + timedelta(days=1)).strftime("%d/%m/%Y")
        valid, msg = validate_time("09:00", future_date)
        assert valid is True
        assert msg == ""

    def test_valid_half_hour(self) -> None:
        """Un slot a las 09:30 debe ser válido."""
        future_date = (datetime.now() + timedelta(days=1)).strftime("%d/%m/%Y")
        valid, msg = validate_time("09:30", future_date)
        assert valid is True

    def test_outside_working_hours(self) -> None:
        """Una hora fuera del horario laboral debe ser inválida."""
        future_date = (datetime.now() + timedelta(days=1)).strftime("%d/%m/%Y")
        valid, msg = validate_time("20:00", future_date)
        assert valid is False

    def test_before_working_hours(self) -> None:
        """Antes de las 8 AM debe ser inválido."""
        future_date = (datetime.now() + timedelta(days=1)).strftime("%d/%m/%Y")
        valid, msg = validate_time("07:00", future_date)
        assert valid is False

    def test_valid_format_single_digit(self) -> None:
        """Una hora con un solo dígito debe ser aceptada."""
        future_date = (datetime.now() + timedelta(days=1)).strftime("%d/%m/%Y")
        valid, msg = validate_time("9:00", future_date)
        assert valid is True

    def test_non_slot_minute(self) -> None:
        """Una hora que no es múltiplo de 30 min debe ser inválida."""
        future_date = (datetime.now() + timedelta(days=1)).strftime("%d/%m/%Y")
        valid, msg = validate_time("09:15", future_date)
        assert valid is False
        assert "30" in msg


class TestNotEmptyValidation:
    """Pruebas para validate_not_empty."""

    def test_valid_string(self) -> None:
        """Un string no vacío debe ser válido."""
        valid, msg = validate_not_empty("Juan", "nombre")
        assert valid is True

    def test_empty_string(self) -> None:
        """Un string vacío debe ser inválido."""
        valid, msg = validate_not_empty("", "nombre")
        assert valid is False

    def test_whitespace_string(self) -> None:
        """Un string con solo espacios debe ser inválido."""
        valid, msg = validate_not_empty("   ", "raza")
        assert valid is False


class TestAvailableSlots:
    """Pruebas para generate_available_slots."""

    def test_all_slots_free(self) -> None:
        """Sin slots ocupados, deben generarse todos."""
        slots = generate_available_slots("01/01/2026", set())
        assert len(slots) == 20  # 8:00 to 17:30, 10h * 2 = 20 slots
        assert "08:00" in slots
        assert "17:30" in slots

    def test_some_slots_occupied(self) -> None:
        """Con algunos slots ocupados, deben omitirse."""
        occupied = {"08:00", "09:00", "10:00"}
        slots = generate_available_slots("01/01/2026", occupied)
        assert "08:00" not in slots
        assert "08:30" in slots
        assert "09:00" not in slots

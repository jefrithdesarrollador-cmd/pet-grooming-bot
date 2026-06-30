"""
Servicio de gestión de clientes.

Maneja el registro, búsqueda y recuperación de información
de clientes y sus mascotas asociadas.
"""

from typing import Optional

from database.interface import DatabaseInterface


class ClientService:
    """Servicio para la gestión de clientes."""

    def __init__(self, db: DatabaseInterface) -> None:
        """Inicializa el servicio.

        Args:
            db: Implementación concreta de DatabaseInterface.
        """
        self._db: DatabaseInterface = db

    def get_or_register_client(
        self, name: str, phone: str, telegram_id: int
    ) -> str:
        """Obtiene un cliente existente o lo registra.

        Args:
            name: Nombre completo.
            phone: Número telefónico.
            telegram_id: ID de Telegram.

        Returns:
            ID del cliente.
        """
        return self._db.get_or_create_client(
            name=name.strip(), phone=phone.strip(), telegram_id=telegram_id
        )

    def get_client_name(self, client_id: str) -> str:
        """Obtiene el nombre de un cliente por ID.

        Args:
            client_id: ID del cliente.

        Returns:
            Nombre del cliente.
        """
        if hasattr(self._db, "get_client_name"):
            return self._db.get_client_name(client_id)
        return client_id

    def get_pet_name(self, pet_id: str) -> str:
        """Obtiene el nombre de una mascota por ID.

        Args:
            pet_id: ID de la mascota.

        Returns:
            Nombre de la mascota.
        """
        if hasattr(self._db, "get_pet_name"):
            return self._db.get_pet_name(pet_id)
        return pet_id

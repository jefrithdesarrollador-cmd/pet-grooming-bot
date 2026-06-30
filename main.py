"""
Punto de entrada principal del Bot de Agendamiento para Estética Canina.

Inicializa el sistema de logging dual (archivo + consola), establece
la conexión con Google Sheets, registra los servicios y handlers
en el bot de Telegram, y arranca el polling.

Ejecución:
    python main.py
"""

import logging
import os
from logging.handlers import RotatingFileHandler

from telegram.ext import ApplicationBuilder, CommandHandler

from config.settings import BOT_TOKEN, ADMIN_IDS
from database.sheets import SheetsDB
from services.appointment_service import AppointmentService
from services.client_service import ClientService
from services.admin_service import AdminService
from bot.handlers.appointment import build_appointment_handler
from bot.handlers.cancel import build_cancel_handler
from bot.handlers.admin import (
    cmd_admin,
    cmd_citas_hoy,
    cmd_estadisticas,
    cmd_mis_citas,
    cmd_help,
)
from bot.error_handler import error_handler


def setup_logging() -> None:
    """Configura el sistema de logging dual.

    Crea dos RotatingFileHandler:
        - logs/app.log: Todos los eventos (INFO+).
        - logs/errors.log: Solo errores (ERROR+).

    Ambos rotan al alcanzar 5 MB con máximo 3 backups.
    """
    os.makedirs("logs", exist_ok=True)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    app_handler = RotatingFileHandler(
        "logs/app.log", maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    app_handler.setLevel(logging.INFO)
    app_handler.setFormatter(formatter)

    error_handler_file = RotatingFileHandler(
        "logs/errors.log", maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    error_handler_file.setLevel(logging.ERROR)
    error_handler_file.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    root_logger.addHandler(app_handler)
    root_logger.addHandler(error_handler_file)
    root_logger.addHandler(console_handler)

    logging.getLogger("httpx").setLevel(logging.WARNING)


async def main() -> None:
    """Función principal asíncrona.

    Inicializa la base de datos, servicios, y arranca el bot.
    """
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Iniciando sistema de agendamiento...")

    db = SheetsDB()
    try:
        db.connect()
        logger.info("Conexión con Google Sheets establecida.")
    except FileNotFoundError:
        logger.warning(
            "Credenciales de Google no encontradas. "
            "El bot funcionará sin persistencia en Sheets."
        )
    except Exception as e:
        logger.error(f"Error al conectar con Google Sheets: {e}")
        logger.warning("Continuando sin conexión a Sheets.")

    appointment_service = AppointmentService(db)
    client_service = ClientService(db)
    admin_service = AdminService(db)

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.bot_data["db"] = db
    app.bot_data["appointment_service"] = appointment_service
    app.bot_data["client_service"] = client_service
    app.bot_data["admin_service"] = admin_service
    app.bot_data["admin_ids"] = ADMIN_IDS

    app.add_handler(build_appointment_handler())
    app.add_handler(build_cancel_handler())

    app.add_handler(CommandHandler("admin", cmd_admin))
    app.add_handler(CommandHandler("citashoy", cmd_citas_hoy))
    app.add_handler(CommandHandler("estadisticas", cmd_estadisticas))
    app.add_handler(CommandHandler("miscitas", cmd_mis_citas))
    app.add_handler(CommandHandler("help", cmd_help))

    app.add_error_handler(error_handler)

    logger.info("Bot iniciado. Esperando mensajes...")
    await app.run_polling(allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())

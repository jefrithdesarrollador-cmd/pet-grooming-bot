# Pet Grooming Bot

Sistema de agendamiento automatizado para estética canina mediante un bot de Telegram con persistencia en Google Sheets.

![Python](https://img.shields.io/badge/Python-3.12+-blue?logo=python)
![Telegram](https://img.shields.io/badge/Telegram-Bot-blue?logo=telegram)
![Google Sheets](https://img.shields.io/badge/Google-Sheets-34A853?logo=googlesheets)
![Tests](https://img.shields.io/badge/tests-51%20passed-green)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

---

## Tabla de Contenidos

- [Descripción General](#descripción-general)
- [Capacidades del Sistema](#capacidades-del-sistema)
- [Arquitectura](#arquitectura)
- [Estructura del Proyecto](#estructura-del-proyecto)
- [Requerimientos](#requerimientos)
- [Instalación](#instalación)
- [Configuración](#configuración)
- [Configuración de Google Sheets](#configuración-de-google-sheets)
- [Uso](#uso)
- [Comandos del Bot](#comandos-del-bot)
- [Flujo de Agendamiento](#flujo-de-agendamiento)
- [Reglas de Negocio](#reglas-de-negocio)
- [Pruebas](#pruebas)
- [Despliegue en Producción](#despliegue-en-producción)
- [Escalabilidad Futura](#escalabilidad-futura)
- [Rendimiento Estimado](#rendimiento-estimado)
- [Seguridad](#seguridad)
- [Licencia](#licencia)

---

## Descripción General

Pet Grooming Bot es un sistema conversacional que permite a los dueños de mascotas agendar citas en una estética canina directamente desde Telegram. El bot guía al usuario paso a paso, valida los datos en tiempo real, consulta la disponibilidad horaria y almacena toda la información en Google Sheets.

El sistema está diseñado con una arquitectura de capas desacopladas que permite migrar fácilmente de Google Sheets a PostgreSQL, añadir una API REST con FastAPI, o integrar WhatsApp Business en el futuro.

## Capacidades del Sistema

### Para clientes
- **Agendamiento guiado**: flujo conversacional de 8 pasos con validación en cada etapa
- **Cancelación por ID**: los clientes cancelan sus citas proporcionando el ID único
- **Consulta de citas**: comando `/miscitas` para ver todas las citas activas
- **Menús interactivos**: selección de servicios y horarios mediante botones inline
- **Mensajes en español**: toda la interfaz en español

### Para administradores
- **Panel de administración**: comando `/admi` con acceso restringido
- **Citas del día**: `/citashoy` muestra todas las citas programadas
- **Estadísticas**: `/estadisticas` genera reportes de servicios y estados
- **Control de acceso**: validación por `ADMIN_IDS` en Telegram

### Técnicas
- **Arquitectura en 3 capas**: handlers → services → database
- **Interfaz abstracta (ABC)**: `DatabaseInterface` permite migrar a cualquier backend
- **Tipado estricto**: 100% del código con anotaciones de tipo
- **Docstrings Google Style**: documentación embebida en cada módulo
- **Logging dual**: `app.log` + `errors.log` con rotación automática (5 MB)
- **51 pruebas unitarias**: validadores, base de datos mock, servicios
- **Inyección de dependencias**: servicios reciben `DatabaseInterface`, no implementaciones concretas

## Arquitectura

```
┌─────────────────────────────────────────────────────────┐
│                   CLIENTES (Telegram)                    │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│               TELEGRAM BOT API                           │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│              SERVIDOR DE APLICACIÓN (Python)             │
│                                                         │
│  ┌─────────────────────────────────────────────────┐   │
│  │  handlers/                                      │   │
│  │  ┌──────────────┐ ┌──────────┐ ┌────────────┐  │   │
│  │  │ appointment  │ │  cancel  │ │   admin    │  │   │
│  │  │ (11 estados) │ │          │ │            │  │   │
│  │  └──────┬───────┘ └────┬─────┘ └─────┬──────┘  │   │
│  └─────────┼──────────────┼──────────────┼─────────┘   │
│            │              │              │              │
│  ┌─────────┼──────────────┼──────────────┼─────────┐   │
│  │  services/             │              │          │   │
│  │  ┌──────────────┐ ┌────┴─────┐ ┌─────┴──────┐  │   │
│  │  │ appointment  │ │  client  │ │   admin    │  │   │
│  │  │   service    │ │ service  │ │  service   │  │   │
│  │  └──────┬───────┘ └────┬─────┘ └─────┬──────┘  │   │
│  └─────────┼──────────────┼──────────────┼─────────┘   │
│            │              │              │              │
│  ┌─────────┴──────────────┴──────────────┴─────────┐   │
│  │  database/                                       │   │
│  │  ┌──────────────────┐  ┌─────────────────────┐  │   │
│  │  │  DatabaseInterface│  │     SheetsDB        │  │   │
│  │  │      (ABC)        │◄─┤  (implementación)   │  │   │
│  │  └──────────────────┘  └──────────┬──────────┘  │   │
│  └───────────────────────────────────┼──────────────┘   │
│                                      │                   │
│  ┌───────────────────────────────────┼──────────────┐   │
│  │  bot/error_handler.py             │              │   │
│  │  (captura global de excepciones)  │              │   │
│  └───────────────────────────────────┼──────────────┘   │
└──────────────────────────────────────┼──────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────┐
│              GOOGLE SHEETS (6 hojas)                     │
│                                                         │
│  Clientes │ Mascotas │ Citas │ Servicios │ Auditoría│Logs│
└─────────────────────────────────────────────────────────┘
```

### Principios de diseño

- **Handlers** solo manejan la interacción con Telegram (entrada/salida)
- **Services** contienen la lógica de negocio pura, sin dependencias de Telegram
- **Database** expone una interfaz abstracta; `SheetsDB` es una implementación concreta
- **Manejo de errores** centralizado en `error_handler.py` que captura excepciones globales

### Patrones utilizados

| Patrón | Aplicación |
|--------|-----------|
| **Inyección de dependencias** | Servicios reciben `DatabaseInterface` por constructor |
| **Interfaz abstracta (ABC)** | `DatabaseInterface` define el contrato, `SheetsDB` lo implementa |
| **ConversationHandler** | `python-telegram-bot` maneja el flujo conversacional con estados |
| **Singleton implícito** | `main.py` crea una única instancia de `SheetsDB` compartida |
| **Strategy** | `validate_*()` son funciones intercambiables para diferentes reglas |
| **Observer** | `error_handler` recibe todos los errores no manejados del bot |

---

## Estructura del Proyecto

```
pet_grooming_bot/
│
├── bot/                            # Capa de presentación (Telegram)
│   ├── __init__.py
│   ├── handlers/
│   │   ├── __init__.py
│   │   ├── appointment.py          # ConversationHandler: flujo de 8 estados
│   │   ├── cancel.py               # ConversationHandler: cancelación por ID
│   │   └── admin.py                # Comandos: /admin, /citashoy, /estadisticas
│   ├── keyboards/
│   │   └── keyboards.py            # InlineKeyboards dinámicos
│   ├── validators/
│   │   └── validators.py           # Validación de teléfono, fecha, hora, slots
│   ├── states/
│   │   └── states.py               # Constantes de estado para ConversationHandler
│   └── error_handler.py            # Captura global de excepciones
│
├── services/                       # Capa de lógica de negocio
│   ├── __init__.py
│   ├── appointment_service.py      # Orquestador de citas (crear, cancelar, consultar)
│   ├── client_service.py           # Gestión de clientes y mascotas
│   └── admin_service.py            # Estadísticas, reportes, control de acceso
│
├── database/                       # Capa de persistencia
│   ├── __init__.py
│   ├── interface.py                # DatabaseInterface (ABC) — contrato abstracto
│   ├── sheets.py                   # SheetsDB — implementación con Google Sheets
│   └── models.py                   # Dataclasses: Client, Pet, Appointment, Service
│
├── notifications/
│   └── notifier.py                 # Sistema de notificaciones (confirmación, recordatorio)
│
├── config/
│   ├── __init__.py
│   ├── settings.py                 # Constantes globales, variables de entorno
│   └── credentials/                # Credenciales de Google Cloud (no versionadas)
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py                 # Fixtures y MockDatabase
│   ├── test_validators.py          # 18 pruebas de validación
│   ├── test_sheets.py              # 13 pruebas de base de datos mock
│   └── test_services.py            # 20 pruebas de servicios
│
├── logs/                           # app.log + errors.log (rotación automática)
├── main.py                         # Punto de entrada
├── requirements.txt                # Dependencias
├── .env.example                    # Template de variables de entorno
├── .gitignore                      # Exclusiones de git
└── README.md                       # Este archivo
```

### Responsabilidades por módulo

| Módulo | Responsabilidad | Depende de |
|--------|----------------|------------|
| `bot/handlers/` | Interacción con Telegram, flujo conversacional | `services/`, `bot/keyboards/`, `bot/validators/` |
| `bot/validators/` | Validación de entradas del usuario | `config/settings.py` |
| `bot/keyboards/` | Construcción de teclados inline | `database/interface.py` |
| `services/` | Lógica de negocio pura | `database/interface.py`, `bot/validators/` |
| `database/interface.py` | Contrato abstracto de persistencia | `database/models.py` |
| `database/sheets.py` | Implementación concreta con Google Sheets | `database/interface.py`, `config/settings.py` |
| `config/settings.py` | Configuración centralizada | `.env` |

---

## Requerimientos

### Software

| Herramienta | Versión | Propósito |
|-------------|---------|-----------|
| Python | 3.12+ | Backend del bot |
| Git | 2.0+ | Control de versiones |
| Cuenta de Google Cloud | — | API de Google Sheets |

### Servicios externos

| Servicio | Propósito | Costo |
|----------|-----------|-------|
| Telegram Bot API | Comunicación con usuarios | Gratis |
| Google Sheets API | Persistencia de datos | Gratis (límites generosos) |
| Google Drive API | Gestión de hojas de cálculo | Gratis |

### Librerías Python (requirements.txt)

| Librería | Propósito |
|----------|-----------|
| `python-telegram-bot>=20.0` | Framework asíncrono para bots de Telegram |
| `gspread>=6.0` | Cliente Python para Google Sheets API |
| `google-auth>=2.0` | Autenticación con Google Cloud |
| `python-dotenv>=1.0` | Carga de variables de entorno desde `.env` |
| `pandas>=2.0` | Análisis de datos y reportes |
| `schedule>=1.2` | Tareas programadas (recordatorios) |
| `pytest>=8.0` | Framework de pruebas unitarias |

---

## Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/tu-usuario/pet-grooming-bot.git
cd pet-grooming-bot
```

### 2. Crear entorno virtual

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux / macOS
python3 -m venv venv
source venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Configurar variables de entorno

```bash
# Windows
copy .env.example .env

# Linux / macOS
cp .env.example .env
```

Edita `.env` con tus credenciales:

```env
BOT_TOKEN=123456:ABCdefGHIjklMNOpqrsTUVwxyz
GOOGLE_CREDENTIALS=config/credentials/credentials.json
SPREADSHEET_ID=1a2b3c4d5e6f7g8h9i0j
```

### 5. Colocar credenciales de Google

Copia el archivo JSON de tu cuenta de servicio de Google Cloud en:

```
config/credentials/credentials.json
```

### 6. Ejecutar

```bash
python main.py
```

---

## Configuración

Toda la configuración centralizada está en `config/settings.py`:

```python
# Horario laboral
WORK_START = 8          # Hora de apertura (8 AM)
WORK_END = 18           # Hora de cierre (6 PM)
SLOT_DURATION = 30      # Duración de cada cita en minutos

# Servicios disponibles
SERVICES = [
    "Baño completo",
    "Corte de pelo",
    "Corte de uñas",
    "Limpieza dental",
    "Paquete completo",
]

# Estados de cita
APPOINTMENT_STATUS = {
    "PENDING":    "Pendiente",
    "CONFIRMED":  "Confirmada",
    "CANCELLED":  "Cancelada",
    "COMPLETED":  "Completada",
}

# IDs de administradores (obtén tu ID con @userinfobot)
ADMIN_IDS = [123456789]
```

---

## Configuración de Google Sheets

### Paso 1: Crear proyecto en Google Cloud Console

1. Ve a [Google Cloud Console](https://console.cloud.google.com/)
2. Crea un nuevo proyecto o selecciona uno existente
3. Habilita las APIs: **Google Sheets API** y **Google Drive API**

### Paso 2: Crear cuenta de servicio

1. En "APIs y Servicios" > "Credenciales", crea una cuenta de servicio
2. Asígnale el rol "Editor"
3. Genera una clave JSON y descárgala como `credentials.json`

### Paso 3: Crear Google Sheet

1. Crea una nueva hoja de cálculo en [sheets.google.com](https://sheets.google.com/)
2. Comparte la hoja con el email de la cuenta de servicio (rol Editor)
3. Copia el ID de la hoja de la URL:

```
https://docs.google.com/spreadsheets/d/1a2b3c4d5e6f7g8h9i0j/edit
                                   └────────── ID ──────────┘
```

### Paso 4: Estructura de las hojas

El sistema crea automáticamente 6 hojas con sus cabeceras al iniciar:

| Hoja | Columnas |
|------|----------|
| **Clientes** | `ID`, `Nombre`, `Teléfono`, `TelegramID` |
| **Mascotas** | `ID`, `Nombre`, `Raza`, `DueñoID` |
| **Citas** | `ID`, `Fecha`, `Hora`, `Servicio`, `ClienteID`, `MascotaID`, `Estado` |
| **Servicios** | `ID`, `Nombre`, `Duración_min`, `Precio`, `Activo` |
| **Auditoría** | `Timestamp`, `Evento`, `Usuario`, `Detalle` |
| **Logs** | `Timestamp`, `Nivel`, `Módulo`, `Mensaje` |

---

## Uso

### Iniciar el bot

```bash
# Activación previa del entorno virtual
venv\Scripts\activate   # Windows
source venv/bin/activate # Linux/Mac

python main.py
```

Salida esperada:

```
2026-06-29 13:00:00 - __main__ - INFO - Iniciando sistema de agendamiento...
2026-06-29 13:00:01 - __main__ - INFO - Conexión con Google Sheets establecida.
2026-06-29 13:00:01 - __main__ - INFO - Bot iniciado. Esperando mensajes...
```

### Interacción desde Telegram

1. Abre Telegram y busca tu bot por su username
2. Envía `/start` para iniciar el agendamiento
3. Sigue las instrucciones del bot paso a paso
4. Al finalizar recibirás un ID único de cita (formato `APT-YYYYMMDD-NNNN`)

---

## Comandos del Bot

### Comandos públicos

| Comando | Descripción | Ejemplo |
|---------|-------------|---------|
| `/start` | Inicia el flujo de agendamiento | `/start` |
| `/help` | Muestra la ayuda del bot | `/help` |
| `/cancelarcita` | Cancela una cita por su ID | `/cancelarcita` → `APT-20260715-0001` |
| `/miscitas` | Lista todas tus citas activas | `/miscitas` |

### Comandos de administrador

| Comando | Descripción | Acceso |
|---------|-------------|--------|
| `/admin` | Muestra el panel de administración | Solo `ADMIN_IDS` |
| `/citashoy` | Lista las citas del día actual | Solo `ADMIN_IDS` |
| `/estadisticas` | Muestra estadísticas generales | Solo `ADMIN_IDS` |

---

## Flujo de Agendamiento

El sistema usa un `ConversationHandler` de `python-telegram-bot` con 8 estados:

```
/start
   │
   ▼
┌──────────────────────────────────────────────┐
│ Estado 1: NAME                              │
│ "¿Cuál es tu nombre completo?"              │
│ Validación: campo no vacío                  │
└──────────────────┬───────────────────────────┘
                   │
                   ▼
┌──────────────────────────────────────────────┐
│ Estado 2: PHONE                             │
│ "Ingresa tu número de teléfono"             │
│ Validación: formato nacional/internacional  │
└──────────────────┬───────────────────────────┘
                   │
                   ▼
┌──────────────────────────────────────────────┐
│ Estado 3: PET_NAME                          │
│ "¿Cómo se llama tu mascota?"                │
│ Validación: campo no vacío                  │
└──────────────────┬───────────────────────────┘
                   │
                   ▼
┌──────────────────────────────────────────────┐
│ Estado 4: PET_BREED                         │
│ "¿Cuál es la raza?"                         │
│ Validación: campo no vacío                  │
└──────────────────┬───────────────────────────┘
                   │
                   ▼
┌──────────────────────────────────────────────┐
│ Estado 5: SERVICE                           │
│ "Selecciona el servicio" (Inline Keyboard)  │
│ Fuente: catálogo de Google Sheets o config  │
└──────────────────┬───────────────────────────┘
                   │
                   ▼
┌──────────────────────────────────────────────┐
│ Estado 6: DATE                              │
│ "Ingresa la fecha (DD/MM/YYYY)"             │
│ Validación: futuro, no domingo, ≤30 días    │
└──────────────────┬───────────────────────────┘
                   │
                   ▼
┌──────────────────────────────────────────────┐
│ Estado 7: TIME                              │
│ "Selecciona una hora" (Inline Keyboard)     │
│ Slots: 8:00–17:30 cada 30 min               │
│ Verificación: disponibilidad en Sheets      │
└──────────────────┬───────────────────────────┘
                   │
                   ▼
┌──────────────────────────────────────────────┐
│ Estado 8: CONFIRM                           │
│ Resumen + Confirmar / Cancelar              │
│ Al confirmar: guarda en Sheets,             │
│ envía ID de cita al usuario                 │
└──────────────────────────────────────────────┘
```

En cualquier momento, el usuario puede escribir `/cancelar` para abortar.

---

## Reglas de Negocio

### Horarios

- **Horario laboral**: 8:00 AM a 6:00 PM
- **Duración de cita**: 30 minutos por slot
- **Slots disponibles**: 08:00, 08:30, 09:00, ..., 17:00, 17:30 (20 slots/día)
- **Domingos**: no se agendan citas
- **Fechas pasadas**: rechazadas automáticamente
- **Mismo día**: no se permiten citas para el día en curso
- **Anticipación máxima**: 30 días

### Citas

- **Una cita por slot**: no se permite doble reserva en la misma fecha y hora
- **ID único**: formato `APT-YYYYMMDD-NNNN` (ej: `APT-20260715-0001`)
- **Cancelación**: solo el dueño de la cita puede cancelarla
- **Slots liberados**: al cancelar, el slot queda disponible para otros

### Validaciones

- **Teléfono**: formato nacional (04141234567) o internacional (+584141234567)
- **Nombre**: no puede estar vacío
- **Mascota**: nombre y raza obligatorios
- **Fechas**: solo se acepta formato `DD/MM/YYYY`

---

## Pruebas

### Ejecutar todas las pruebas

```bash
python -m pytest tests/ -v
```

### Ejecutar pruebas por módulo

```bash
# Solo validadores
python -m pytest tests/test_validators.py -v

# Solo base de datos (mock)
python -m pytest tests/test_sheets.py -v

# Solo servicios
python -m pytest tests/test_services.py -v
```

### Cobertura actual

```
51 passed in 0.15s

tests/test_validators.py .............. 18 tests
tests/test_sheets.py    .............   13 tests
tests/test_services.py  ................ 20 tests
```

### Estructura de pruebas

Las pruebas usan `MockDatabase` (definido en `conftest.py`) que implementa `DatabaseInterface` completamente en memoria, sin dependencia de Google Sheets. Esto permite:

- Pruebas rápidas (sin latencia de red)
- Pruebas determinísticas (sin datos externos cambiantes)
- Cobertura completa de la lógica de negocio

---

## Despliegue en Producción

### Opción 1: VPS con systemd (Linux)

```ini
# /etc/systemd/system/pet-grooming-bot.service
[Unit]
Description=Pet Grooming Telegram Bot
After=network.target

[Service]
Type=simple
User=botuser
WorkingDirectory=/home/botuser/pet-grooming-bot
ExecStart=/home/botuser/pet-grooming-bot/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable pet-grooming-bot
sudo systemctl start pet-grooming-bot
```

### Opción 2: Docker

```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "main.py"]
```

### Opción 3: Servicio Windows (NSSM)

```bash
nssm install PetGroomingBot "C:\ruta\venv\Scripts\python.exe" "C:\ruta\main.py"
nssm set PetGroomingBot AppDirectory "C:\ruta\pet_grooming_bot"
nssm start PetGroomingBot
```

### Costos operativos estimados

| Recurso | Costo mensual |
|---------|:---:|
| VPS básico (1 vCPU, 1 GB RAM) | $5–10 USD |
| Google Sheets API | Gratis |
| Telegram Bot API | Gratis |
| Dominio (opcional) | ~$1 USD |
| **Total** | **$5–15 USD** |

---

## Escalabilidad Futura

La arquitectura basada en `DatabaseInterface` (ABC) permite migrar sin refactorizar la lógica de negocio:

| Migración | Cambio requerido |
|-----------|-----------------|
| **Google Sheets → PostgreSQL** | Implementar `PostgresDB(DatabaseInterface)` |
| **API REST** | Añadir `FastAPI` + `uvicorn`, reutilizando `services/` |
| **Panel web** | Frontend (React/Vue) consumiendo la API REST |
| **WhatsApp Business** | Implementar nuevo handler, reutilizar `services/` |
| **Pagos en línea** | Integrar Stripe/MercadoPago en `services/` |
| **Dashboard analítico** | Consultas SQL/Sheets + visualización |
| **Docker Compose** | `bot + postgres + adminer` en contenedores |
| **Kubernetes** | Escalar horizontalmente el bot para alta demanda |

---

## Rendimiento Estimado

| Métrica | Valor |
|---------|-------|
| Usuarios simultáneos | 20–50 |
| Citas diarias | 100–300 |
| Tiempo de respuesta | 1–3 segundos |
| Disponibilidad | 99% |
| Uso de RAM | 100–300 MB |
| Uso de CPU | Bajo |

### Optimizaciones implementadas

- **Caché temporal**: slots consultados se almacenan en `context.user_data`
- **Asíncrono**: `python-telegram-bot` v20+ usa `asyncio` nativo
- **Llamadas minimizadas a Sheets**: consultas por lotes, no celda por celda
- **RotatingFileHandler**: logs rotan a 5 MB, máximo 3 backups

---

## Seguridad

### Controles implementados

| Control | Descripción |
|---------|-------------|
| `.env` para secretos | Tokens y credenciales nunca en código fuente |
| `.gitignore` | Excluye `.env`, `credentials/*.json`, logs |
| Validación de entradas | Teléfono, fecha, hora: rechaza formatos inválidos |
| Comandos admin restringidos | Verificación por `ADMIN_IDS` |
| Logs de auditoría | Toda operación (crear/cancelar) registrada en Sheets |
| Manejo global de errores | El bot nunca crashea; errores notificados al admin |
| Permisos mínimos | Cuenta de servicio con acceso solo a la hoja específica |

### Variables en `.env`

```env
BOT_TOKEN=            # Nunca compartir
SPREADSHEET_ID=       # Solo compartir con colaboradores
```

---

## Licencia

MIT — Uso libre para fines académicos y comerciales.

---

## Contacto

¿Preguntas, sugerencias o contribuciones? Abre un issue en el repositorio.

---

*Desarrollado como proyecto académico con arquitectura de nivel profesional.*

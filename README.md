# 🚂 IRCTC Ticket Booking Reminder System

A **production-ready** FastAPI backend that automatically reminds users when the IRCTC ticket booking window opens for their journey — via **Email**, with an extensible architecture for **SMS / WhatsApp**.

---

## 📋 Business Logic

| Event | Timing |
|---|---|
| IRCTC booking opens | **60 days before journey date** at **08:00 AM IST** |
| Reminder 1 | 48 hours before booking opens |
| Reminder 2 | 24 hours before booking opens |
| Reminder 3 | 12 hours before booking opens |

All time calculations are **IST-safe** and stored as UTC in the database.

---

## 🗂️ Project Structure

```
irctc-reminder/
├── app/
│   ├── main.py                  # FastAPI app factory + lifespan
│   ├── config.py                # Pydantic BaseSettings
│   ├── database.py              # Async SQLAlchemy engine & session
│   ├── logger.py                # Centralized logging
│   ├── api/
│   │   └── routes/
│   │       ├── reminders.py     # POST / GET / DELETE /reminders
│   │       └── health.py        # GET /health
│   ├── models/
│   │   └── reminder.py          # BookingReminder + ReminderLog ORM models
│   ├── schemas/
│   │   └── reminder.py          # Pydantic request/response schemas
│   ├── services/
│   │   └── reminder_service.py  # Business logic layer
│   ├── repositories/
│   │   └── reminder_repository.py  # Data access layer
│   ├── notifications/
│   │   └── notifiers.py         # Email / SMS / WhatsApp notifiers
│   ├── scheduler/
│   │   └── scheduler.py         # APScheduler (polls every 5 min)
│   └── utils/
│       └── datetime_utils.py    # IST-safe date calculations
├── alembic/
│   ├── env.py                   # Async Alembic configuration
│   └── versions/                # Migration files (generated)
├── tests/
│   ├── conftest.py
│   ├── test_datetime_utils.py
│   └── test_api.py
├── .env.example
├── alembic.ini
├── Dockerfile
├── docker-compose.yml
├── pytest.ini
└── requirements.txt
```

---

## 🚀 Quick Start

### Option A — Docker (Recommended)

```bash
# 1. Clone and configure
cp .env.example .env
# Edit .env with your SMTP credentials

# 2. Build and run
docker compose up --build

# 3. Apply migrations
docker compose exec api alembic upgrade head

# API is live at http://localhost:8000
# Swagger UI:    http://localhost:8000/docs
```

### Option B — Local Development

**Prerequisites:** Python 3.12+, PostgreSQL 14+

```bash
# 1. Create virtual environment
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
.venv\Scripts\activate           # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env — set DATABASE_URL and SMTP_* variables

# 4. Run DB migrations
alembic upgrade head

# 5. Start the API server
uvicorn app.main:app --reload --port 8000
```

---

## 📡 API Reference

### Create a Booking Reminder

```http
POST /api/v1/reminders/
Content-Type: application/json

{
  "email": "john.doe@example.com",
  "journey_date": "2026-08-15",
  "train_number": "12302",
  "train_name": "Rajdhani Express",
  "from_station": "NDLS",
  "to_station": "HWH"
}
```

**Response `201`**
```json
{
  "success": true,
  "message": "Booking reminder created successfully.",
  "data": {
    "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "email": "john.doe@example.com",
    "journey_date": "2026-08-15T00:00:00Z",
    "booking_open_at": "2026-06-16T02:30:00Z",
    "is_active": true,
    "reminder_logs": [
      { "offset_label": "48h", "scheduled_at": "2026-06-14T02:30:00Z", "status": "pending" },
      { "offset_label": "24h", "scheduled_at": "2026-06-15T02:30:00Z", "status": "pending" },
      { "offset_label": "12h", "scheduled_at": "2026-06-15T14:30:00Z", "status": "pending" }
    ]
  }
}
```

### Get a Reminder

```http
GET /api/v1/reminders/{reminder_id}
```

### Cancel a Reminder

```http
DELETE /api/v1/reminders/{reminder_id}
```

### Health Check

```http
GET /health
```

---

## ⚙️ Configuration Reference

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | — | PostgreSQL async connection string |
| `SMTP_HOST` | `smtp.gmail.com` | SMTP server host |
| `SMTP_PORT` | `587` | SMTP port |
| `SMTP_USERNAME` | — | SMTP login |
| `SMTP_PASSWORD` | — | SMTP password / app password |
| `EMAIL_FROM` | — | Sender email address |
| `BOOKING_OPEN_DAYS_BEFORE` | `60` | Days before journey booking opens |
| `BOOKING_OPEN_HOUR` | `8` | Booking open hour (IST, 24h) |
| `REMINDER_OFFSETS_HOURS` | `[48,24,12]` | Hours before booking to remind |
| `LOG_LEVEL` | `INFO` | Logging level |
| `DEBUG` | `false` | Enables SQLAlchemy echo + uvicorn reload |

---

## 🗃️ Database Migrations

```bash
# Generate a new migration after model changes
alembic revision --autogenerate -m "describe your change"

# Apply all pending migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1
```

---

## 🧪 Running Tests

```bash
pytest -v
```

---

## 🔔 Extending Notifications

To add SMS (e.g. Twilio) or WhatsApp, implement the `BaseNotifier` interface in `app/notifications/notifiers.py`:

```python
class TwilioSMSNotifier(BaseNotifier):
    async def send(self, recipient, subject, body_text, body_html=None) -> bool:
        # Call Twilio API here
        ...
```

Then register it in the `get_notifier()` factory:
```python
"sms": TwilioSMSNotifier(),
```

---

## 🏗️ Architecture

```
HTTP Request → FastAPI Router → Service Layer → Repository (DAL) → PostgreSQL
                                     ↑
                            APScheduler (every 5 min)
                                     ↓
                            Notifier (Email / SMS / WhatsApp)
```

- **Router** — input/output only; no business logic
- **Service** — orchestrates logic, idempotency, notification dispatch
- **Repository** — all SQL queries isolated here
- **Notifier** — pluggable channel abstraction

---

## 📄 License

MIT

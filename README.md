# Warehouse Management System — Backend API (`wms-api`)

Django REST Framework API for the 5×5 Warehouse Management System.

## Supported Runtime
- **Python:** 3.12 (tested on Python 3.12.2)

## Local Setup & Execution

1. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   # macOS/Linux: source .venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**
   Copy `.env.example` to `.env` and fill in disposable local passwords for the `EVAL_*` variables.

4. **Run migrations:**
   ```bash
   python manage.py migrate --noinput
   ```

5. **Seed demo data (idempotent):**
   ```bash
   python manage.py seed_demo
   ```

6. **Start the server:**
   ```bash
   python manage.py runserver 127.0.0.1:8000 --noreload
   ```

Health check endpoint (unauthenticated): `GET /health/` → `{"status": "ok"}`.

## Environment Variables

| Variable | Description |
| :--- | :--- |
| `DJANGO_SECRET_KEY` | Django cryptographic signing key |
| `DJANGO_DEBUG` | `True` for local development, `False` in production |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated allowed hostnames |
| `CORS_ALLOWED_ORIGINS` | Comma-separated allowed frontend origins |
| `SQLITE_PATH` | File path for local SQLite database (defaults to `db.sqlite3`) |
| `DATABASE_URL` | PostgreSQL connection URL (used in hosted deployment) |
| `EVAL_ADMIN_USERNAME` / `EVAL_ADMIN_PASSWORD` | Admin demo account credentials |
| `EVAL_AUDITOR_USERNAME` / `EVAL_AUDITOR_PASSWORD` | Auditor demo account credentials |
| `EVAL_TECHNICIAN_USERNAME` / `EVAL_TECHNICIAN_PASSWORD` | Technician demo account credentials |

## Local vs. Deployed Differences
- **Database:** Local evaluation uses SQLite via `SQLITE_PATH`. Hosted deployment uses persistent PostgreSQL via `DATABASE_URL` with SSL (`sslmode=require`).
- **Server:** Local evaluation runs `manage.py runserver --noreload`. Hosted deployment runs behind `gunicorn` with `whitenoise` for static files and `DJANGO_DEBUG=False`.
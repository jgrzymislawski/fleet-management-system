
# Flotish – Fleet Management System

Flotish is a web-based fleet management application developed as an engineering thesis project.

The system helps companies manage their vehicles, drivers, maintenance records, documents, and important deadlines in one place.

## Features

- Vehicle and driver management
- Multi-organization support with role-based access control
- Vehicle assignments and service history
- Document management and expiration tracking
- Automated email notifications and alerts
- Fleet statistics and PDF/Excel reports
- Activity logs and user management
- JWT authentication with HttpOnly cookies

## Tech Stack

**Frontend**
- React 19
- JavaScript
- Vite
- Tailwind CSS

**Backend**
- Python 3.13
- Django 6
- Django REST Framework
- PostgreSQL 17
- Redis
- JWT Authentication

**Infrastructure**
- Docker & Docker Compose
- Nginx
- Caddy (HTTPS)
- GitHub Actions

## Getting Started

### Prerequisites

- Docker
- Docker Compose
- Git

### 1. Clone the repository

```bash
git clone https://github.com/jgrzymislawski/fleet-management-system.git
cd fleet-management-system
```

### 2. Configure environment variables

Create a `.env` file from the example:

**Windows (PowerShell):**
```powershell
Copy-Item backend\.env.example backend\.env
```

**Git Bash / Linux / macOS:**
```bash
cp backend/.env.example backend/.env
```

Update `SECRET_KEY` and `POSTGRES_PASSWORD` in `backend/.env` with your own secure values.

### 3. Start the application

```bash
docker compose up -d --build
```

### 4. Apply database migrations

```bash
docker compose exec backend python manage.py migrate
```

### 5. Create an administrator

```bash
docker compose exec backend python manage.py createsuperuser
```

Sign in to Django Admin and add an active organization. The organization form
also creates the first company and its administrator. Use the organization
administrator account to sign in to the frontend.

### 6. Open the application

- **Frontend:** http://localhost:5173
- **API health check through the frontend:** http://localhost:5173/api/health/live/
- **Django Admin:** http://localhost:8000/admin/

### If a local port is already in use

Set the published ports in the root `.env` file next to `docker-compose.yml`.
Keep your existing entries if the file already exists.

```dotenv
FLOTISH_BACKEND_PORT=8001
FLOTISH_FRONTEND_PORT=5174
```

Set `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` to
`http://localhost:5174` in `backend/.env`. Run `docker compose up -d`
and check the published ports with `docker compose ps`. Use
`http://localhost:5174/login` for Flotish and `http://localhost:8001/admin/`
for Django Admin.

### Stop the application

```bash
docker compose down
```

## Production release checks

Use `docker-compose.prod.yml` from the existing deployment directory. Preserve
the Compose project name so the deployment uses the same database and media
volumes. Take and verify a backup of both before updating containers. The
backend runs migrations on startup.

Review the existing `backend/.env.production` privately against
`backend/.env.production.example`. Keep your current database credentials and
`SECRET_KEY`. Check the HTTPS origins, cookie settings, `DEBUG=False`, and
SMTP configuration. Keep `127.0.0.1` in `ALLOWED_HOSTS` for the backend
health check.

```bash
docker compose -f docker-compose.prod.yml config --quiet
docker compose -f docker-compose.prod.yml run --rm --no-deps backend python manage.py check --deploy --fail-level ERROR
```

Review any reported warnings before continuing. After deploying, check the
containers and the public readiness endpoint.

```bash
docker compose -f docker-compose.prod.yml ps
curl --fail --silent --show-error https://flotish.pl/api/health/ready/
```

Sign in with a test organization account. Check that the dashboard opens,
a protected document opens through the application, and signing out requires
a new sign-in to open the dashboard again.

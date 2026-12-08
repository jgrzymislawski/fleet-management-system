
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

**Linux / macOS:**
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

### Stop the application

```bash
docker compose down
```

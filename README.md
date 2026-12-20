<p align="center">
  <img src="frontend/public/favicon.svg" alt="Flotish logo" width="100">
</p>

<h1 align="center">Flotish – Fleet Management System</h1>

<p align="center">
  Web-based fleet management application developed as an engineering thesis project.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=white" alt="React">
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Django-6-092E20?logo=django&logoColor=white" alt="Django">
  <img src="https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white" alt="Docker">
</p>

<p align="center">
  <a href="https://github.com/jgrzymislawski/fleet-management-system/actions/workflows/backend.yml">
    <img src="https://github.com/jgrzymislawski/fleet-management-system/actions/workflows/backend.yml/badge.svg?branch=main" alt="Backend CI">
  </a>
  <a href="https://github.com/jgrzymislawski/fleet-management-system/actions/workflows/frontend.yml">
    <img src="https://github.com/jgrzymislawski/fleet-management-system/actions/workflows/frontend.yml/badge.svg?branch=main" alt="Frontend CI">
  </a>
</p>

<p align="center">
  <a href="https://flotish.pl"><strong>Live Application</strong></a>
  ·
  <a href="https://flotish.pl/podglad"><strong>Application Preview</strong></a>
  ·
  <a href="https://github.com/jgrzymislawski/fleet-management-system/releases"><strong>Releases</strong></a>
</p>

---

## Overview

Flotish is a web-based fleet management system designed to help companies organize and monitor their vehicles, drivers, maintenance records, documents, and important deadlines in one place.

The application was developed as an engineering thesis project, with a focus on practical business requirements, data security, multi-organization support, maintainability, and production deployment.

The system is deployed on a VPS and accessible at:

**https://flotish.pl**

## Features

### Fleet Management

- Vehicle management
- Driver management
- Driver-to-vehicle assignments
- Vehicle service and maintenance history
- Vehicle document management
- Document expiration tracking
- Advanced filtering and search
- Bulk data editing
- Excel data import

### Organization Management

- Multi-organization support
- Management of multiple companies within an organization
- Role-based access control
- Company-level access permissions
- Configurable access to driver data
- Restricted access to medical examination dates
- User management
- Activity and change history

### Notifications and Reporting

- Automated email notifications
- Upcoming and overdue deadline alerts
- Configurable notification preferences
- Fleet statistics
- Maintenance cost reports
- PDF and Excel reports
- Data export

## Screenshots

### Dashboard

![Flotish dashboard](frontend/src/assets/pulpit.webp)

### Vehicle Management

![Flotish vehicle management](frontend/src/assets/samochody.webp)

### Driver Management

![Flotish driver management](frontend/src/assets/kierowcy.webp)

More information is available on the [application preview page](https://flotish.pl/podglad).



## Tech Stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 19, JavaScript, CSS, Vite |
| Backend | Python 3.13, Django 6, Django REST Framework |
| Database | PostgreSQL 17 |
| Cache | Redis 7.4 |
| Authentication | JWT, Django REST Framework Simple JWT |
| Application Server | Gunicorn |
| Web Server | Nginx |
| Reverse Proxy | Caddy |
| Containerization | Docker, Docker Compose |
| Continuous Integration | GitHub Actions |
| Reporting | ReportLab, OpenPyXL |
| Activity Logging | Django Auditlog |

## Getting Started

### Prerequisites

- Docker
- Docker Compose
- Git

Python, Node.js, PostgreSQL, and Redis are provided through Docker containers when using Docker Compose.

### 1. Clone the repository

```bash
git clone https://github.com/jgrzymislawski/fleet-management-system.git
cd fleet-management-system
```

### 2. Configure environment variables

Create a local environment configuration file.

**Windows (PowerShell):**

```powershell
Copy-Item backend\.env.example backend\.env
```

**Linux / macOS / Git Bash:**

```bash
cp backend/.env.example backend/.env
```

Update `SECRET_KEY` and `POSTGRES_PASSWORD` in `backend/.env` with your own secure values.

Do not commit environment files containing credentials or secrets.

### 3. Start the application

```bash
docker compose up -d --build
```

### 4. Apply database migrations

```bash
docker compose exec backend python manage.py migrate
```

### 5. Create a system administrator

```bash
docker compose exec backend python manage.py createsuperuser
```

Sign in to Django Admin and create an active organization.

The organization form also creates the first company and its administrator.

Use the organization administrator account to sign in to the Flotish frontend.

### 6. Open the application

| Service | Address |
| --- | --- |
| Frontend | http://localhost:5173 |
| Login | http://localhost:5173/login |
| API liveness check | http://localhost:5173/api/health/live/ |
| API readiness check | http://localhost:5173/api/health/ready/ |
| Django Admin | http://localhost:8000/admin/ |

### Changing local ports

If the default ports are already in use, create or update the root `.env` file next to `docker-compose.yml`:

```dotenv
FLOTISH_BACKEND_PORT=8001
FLOTISH_FRONTEND_PORT=5174
```

Update the following variables in `backend/.env`:

```dotenv
CORS_ALLOWED_ORIGINS=http://localhost:5174
CSRF_TRUSTED_ORIGINS=http://localhost:5174
```

Restart the services:

```bash
docker compose up -d
docker compose ps
```

The application will be available at:

- Frontend: http://localhost:5174
- Django Admin: http://localhost:8001/admin/

### Stop the application

```bash
docker compose down
```

This stops the containers without removing the database volume.

## Testing

The project includes automated backend tests covering business logic, API endpoints, authentication, authorization, data validation, and organization-level data isolation.

The test suite includes checks for:

- Vehicle and driver management
- User authentication and authorization
- Organization and company access permissions
- Data isolation between organizations
- Document access and file lifecycle
- Notification delivery
- Secure spreadsheet imports
- Activity history access

### Run backend tests

```bash
docker compose exec -T backend python manage.py test
```

### Verify Django configuration

```bash
docker compose exec -T backend python manage.py check
```

### Verify database migrations

```bash
docker compose exec -T backend python manage.py makemigrations --check --dry-run
```

### Verify Python dependencies

```bash
docker compose exec -T backend python -m pip check
```

### Frontend checks

To run frontend checks directly on the host, Node.js 24 and npm are required.

```bash
cd frontend
npm ci
npm run lint
npm run build
```

## Continuous Integration

GitHub Actions automatically verifies the project on pushes and pull requests targeting the `main` branch.

### Backend CI

- Python dependency installation
- Django system checks
- Database migration verification
- Database migration execution
- Automated backend tests

### Frontend CI

- Node.js dependency installation
- ESLint code analysis
- Production build verification

Workflow execution results are available in the [Actions tab](https://github.com/jgrzymislawski/fleet-management-system/actions).

## Security

The application implements multiple security mechanisms:

- JWT-based authentication
- Refresh tokens stored in HttpOnly cookies
- Refresh token rotation and blacklisting
- CSRF protection
- Login rate limiting
- Role-based access control
- Organization-level data isolation
- Company-level access permissions
- Protected document downloads
- Input and uploaded file validation
- Automatic logout after inactivity
- HTTPS in the production environment
- Restricted access to sensitive driver data
- Environment-based configuration
- Non-root backend execution in production

The production deployment also uses scheduled backups, backup retention, and disk monitoring.

## Author

**Jakub Grzymisławski**

Computer Science student at Collegium Witelona in Legnica.

- GitHub: [jgrzymislawski](https://github.com/jgrzymislawski)
- Project website: [flotish.pl](https://flotish.pl)

---

<p align="center">
  Flotish – Fleet Management System
</p>

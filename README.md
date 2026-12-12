# Employee Access & Ticket Management System

A role-based employee access and ticket management REST API built using **FastAPI, PostgreSQL, SQLAlchemy and JWT authentication**.

The system allows employees to raise support tickets, support agents to manage assigned tickets, and administrators to manage users and monitor ticket activity.

## Key Features

- JWT-based authentication and authorization
- Role-Based Access Control (RBAC)
- Employee, Admin, Manager and Support roles
- Ticket creation, assignment and status management
- Ticket comments and audit logging
- Pagination, filtering and search
- PostgreSQL database with SQLAlchemy ORM
- Database migrations using Alembic
- Automated testing using Pytest
- Docker and Docker Compose support

## Technology Stack

- **Backend:** Python, FastAPI
- **Database:** PostgreSQL
- **ORM:** SQLAlchemy
- **Authentication:** JWT, Passlib, bcrypt
- **Migrations:** Alembic
- **Testing:** Pytest, HTTPX
- **Containerization:** Docker, Docker Compose

## Running with Docker

### Prerequisites

- Docker Desktop
- Docker Compose

### Setup

1. Clone the repository.
2. Create a `.env` file using `.env.example` as a template.
3. Set your database password and a secure `SECRET_KEY`.
4. Ensure `DB_PASSWORD` and the password in `DATABASE_URL` match.

### Start the application

```bash
docker compose up -d --build
```

### Run database migrations

```bash
docker compose exec api alembic upgrade head
```

### Access the application

- **API:** http://localhost:8000
- **Swagger documentation:** http://localhost:8000/docs

### Useful Docker commands

```bash
# View running containers
docker compose ps

# View API logs
docker compose logs api

# View database logs
docker compose logs db

# Stop containers
docker compose stop

# Start stopped containers
docker compose start

# Stop and remove containers
docker compose down
```

### Database Persistence

PostgreSQL data is stored in a Docker named volume called `postgres_data`.

Running `docker compose down` preserves database data.

**Warning:** Avoid `docker compose down -v` unless you intentionally want to delete the database volume.

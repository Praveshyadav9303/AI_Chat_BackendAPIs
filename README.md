# FastAPI Auth API

Production-ready FastAPI authentication API using PostgreSQL, SQLAlchemy, Alembic, JWT access/refresh tokens, bcrypt password hashing, Pydantic validation, and OTP-based verification and password reset flows.

## Features

- Register with email, phone, or both
- Email or phone OTP account verification
- Password login with verified-account enforcement
- Forgot password and reset password with expiring OTPs
- JWT access and refresh token authentication
- SQLAlchemy ORM with PostgreSQL
- Alembic migrations
- Pydantic settings loaded from `.env`
- Swagger docs at `/docs`
- Centralized API error responses

## Create The Project With uv

```bash
mkdir fastapi-auth-api
cd fastapi-auth-api
uv init --app --python 3.11
uv add fastapi "uvicorn[standard]" sqlalchemy "psycopg[binary]" alembic pydantic-settings python-dotenv "python-jose[cryptography]" "passlib[bcrypt]" bcrypt email-validator python-multipart twilio
uv add --dev ruff
```

This repository already contains the final scaffold and code.

## Local Setup

```bash
cp .env.example .env
uv sync
```

Update `.env` with a strong `JWT_SECRET_KEY` and your PostgreSQL credentials.

## PostgreSQL Setup

Using local PostgreSQL:

```bash
createdb auth_db
psql -d auth_db -c "CREATE USER auth_user WITH PASSWORD 'auth_password';"
psql -d auth_db -c "GRANT ALL PRIVILEGES ON DATABASE auth_db TO auth_user;"
```

Then set:

```env
DATABASE_URL=postgresql+psycopg://auth_user:auth_password@localhost:5432/auth_db
```

If your database password contains special URL characters, encode them. For example, `@` must be written as `%40`:

```env
DATABASE_URL=postgresql+psycopg://postgres:pass%40123@localhost:5432/auth_db
```

Using Docker:

```bash
docker run --name auth-postgres \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=Kapil@123 \
  -e POSTGRES_DB=auth_db \
  -p 5432:5432 \
  -d postgres:16

  or

docker run --name auth-postgres \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=Kapil@123 \
  -e POSTGRES_DB=auth_db \
  -p 5432:5432 \
  -v auth-postgres-data:/var/lib/postgresql/data \
  -d postgres:16
```

## Alembic Commands

Initialize Alembic in a new project:

```bash
uv run alembic init alembic
```

Generate a migration after model changes:

```bash
uv run alembic revision --autogenerate -m "initial auth tables"
```

If `uv` cannot write to `~/.cache/uv` in your environment, use a project-local cache:

```bash
uv --cache-dir .uv-cache run alembic revision --autogenerate -m "describe model changes"
```

Apply migrations:

```bash
uv run alembic upgrade head
```

View local database records in the browser:

```bash
uv run uvicorn app.main:app --reload
```

Then open `http://localhost:8000/admin/db`. This development-only page shows recent `users`
and `otp_tokens` records after the Alembic migrations have been applied.

Rollback one migration:

```bash
uv run alembic downgrade -1
```

This project includes an initial migration at `alembic/versions/202607050001_initial_auth_tables.py`.

## Run The API

```bash
uv run uvicorn app.main:app --reload
```

Open:

- Swagger: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>
- Health: <http://127.0.0.1:8000/health>

## API Requests

For the GPT-style chat history endpoints, including request and response JSON for every
chat, message, assistant metadata, and user-context API, see
[`docs/chat_history_api.md`](docs/chat_history_api.md).

Register:

```bash
curl -X POST http://127.0.0.1:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"praveshenter9303@gmail.com","password":"StrongPassword123"}'
```

In development, OTPs are logged by the email and SMS services. In production, configure SMTP and Twilio in `.env`.

Verify:

```bash
curl -X POST http://127.0.0.1:8000/auth/verify \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","otp":"123456"}'
```

Login:

```bash
curl -X POST http://127.0.0.1:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"identifier":"user@example.com","password":"StrongPassword123"}'
```

Refresh access token:

```bash
curl -X POST http://127.0.0.1:8000/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"<refresh_token>"}'
```

Get current user:

```bash
curl http://127.0.0.1:8000/auth/me \
  -H "Authorization: Bearer <access_token>"
```

Forgot password:

```bash
curl -X POST http://127.0.0.1:8000/auth/forgot-password \
  -H "Content-Type: application/json" \
  -d '{"identifier":"user@example.com"}'
```

Reset password:

```bash
curl -X POST http://127.0.0.1:8000/auth/reset-password \
  -H "Content-Type: application/json" \
  -d '{"identifier":"user@example.com","otp":"123456","new_password":"NewStrongPassword123"}'
```

## Project Structure

```txt
app/
  main.py
  core/
    config.py
    security.py
    database.py
  models/
    user.py
    otp.py
  schemas/
    auth.py
    user.py
  api/
    routes/
      auth.py
  services/
    auth_service.py
    email_service.py
    sms_service.py
    otp_service.py
  utils/
    exceptions.py
alembic/
  versions/
alembic.ini
.env.example
pyproject.toml
README.md
```

## Security Notes

- Use a long random `JWT_SECRET_KEY` in production.
- Serve only over HTTPS outside local development.
- Store refresh tokens client-side in secure, HTTP-only cookies when used from browsers.
- OTPs expire and previous unused OTPs for the same purpose are invalidated when a new one is issued.
- Forgot-password responses do not reveal whether an account exists.
- Passwords are hashed with bcrypt and never returned by the API.
- Add rate limiting before public production exposure, especially on OTP, login, and reset endpoints.
- Consider hashing OTPs at rest for stricter production requirements.
- Add token revocation or refresh-token rotation if you need session invalidation.

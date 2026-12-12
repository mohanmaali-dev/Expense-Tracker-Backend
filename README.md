# Expense Tracker

Production-oriented expense tracker with a FastAPI/PostgreSQL backend and a React/Vite frontend.
Both applications are organized by feature so developers can work on one business area without
navigating unrelated global folders.

## Features

- Registration with email OTP verification
- Argon2 password hashing and rotating JWT refresh sessions
- User profiles
- Private personal expenses with date/category filters and monthly summaries
- Personal categories with useful defaults
- Groups with owner, administrator, and member roles
- Group categories with six defaults and custom category management
- Equal, exact, and percentage expense splits
- Expense notifications by email
- Group balances, simplified debts, and settlements
- PostgreSQL migrations and focused automated tests

## Project structure

```text
app/
├── api/router.py             # Combines feature routers
├── core/                     # Configuration, security, application errors
├── db/                       # SQLAlchemy base and session
├── modules/
│   ├── auth/                 # OTP, login, tokens, sessions
│   ├── users/                # Profiles
│   ├── groups/               # Groups, memberships, permissions
│   ├── personal/             # Private expenses, categories, summaries
│   ├── categories/           # Default and custom categories
│   ├── expenses/             # Expenses and split calculation
│   ├── settlements/          # Balances and payments
│   └── email/                # Console and SMTP delivery
├── shared/dependencies.py    # Authenticated user and DB dependencies
└── main.py                   # FastAPI application

migrations/                   # Alembic migrations
tests/                        # Tests grouped by feature
frontend/                     # React, TypeScript, Vite, and Tailwind application
```

Every feature follows the same small pattern:

- `router.py`: HTTP input and output only.
- `schemas.py`: Pydantic request and response models.
- `service.py`: business rules and database operations.
- `model.py`: SQLAlchemy tables.

See [Architecture](docs/ARCHITECTURE.md) for the request flow and design rules.

## Setup

Requirements: Python 3.11+ and PostgreSQL 16+.

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
cp .env.example .env
```

Create the PostgreSQL user and database using your preferred local or hosted PostgreSQL setup, then
set `EXPENSE_DATABASE_URL` in `.env`.

Apply migrations and run the API:

```bash
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload
```

API documentation is available at `http://localhost:8000/docs`.

Start the frontend in another terminal:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

The web application is available at `http://localhost:5173`. See
[frontend/README.md](frontend/README.md) for its structure, theme configuration, and commands.

## Email configuration

Local development uses the `console` backend. OTPs and notifications are written to the API log:

```env
EXPENSE_EMAIL_BACKEND=console
```

Production SMTP example:

```env
EXPENSE_EMAIL_BACKEND=smtp
EXPENSE_EMAIL_FROM=no-reply@your-domain.com
EXPENSE_SMTP_HOST=smtp.your-provider.com
EXPENSE_SMTP_PORT=587
EXPENSE_SMTP_USERNAME=your-username
EXPENSE_SMTP_PASSWORD=your-password
EXPENSE_SMTP_USE_TLS=true
```

## Registration flow

1. `POST /api/v1/auth/register`
2. Read the six-digit OTP from email (or the console log locally).
3. `POST /api/v1/auth/verify-email`
4. `POST /api/v1/auth/login`

Unverified users cannot log in or be added to groups.

## Quality checks

```bash
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/ruff format --check .
cd frontend && npm run lint && npm run build
```

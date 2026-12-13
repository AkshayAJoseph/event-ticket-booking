# TicketBook — Event Ticket Booking System

A full-stack Event Ticket Booking System built with **FastAPI**, **PostgreSQL**, **React**, and **Tailwind CSS** using Test-Driven Development (TDD).

## Live Demo

- **Frontend (Cloudflare Pages):** https://event-ticket-booking.akshayjoseph003.workers.dev/
- **Backend API & Swagger Docs (Render):** https://ticketbook-api-du0r.onrender.com/docs
- **Demo Admin Login:** `admin@ticketbook.com` / `AdminPassword123!`

_(Note: The backend runs on Render's free tier, so the first request after inactivity may take ~30–50 seconds to wake up.)_

## Features

- **Authentication & RBAC:** User registration, login, bcrypt password hashing, JWT authentication, and Admin-only guards (initial Admin bootstrapped via seed script—no public admin self-registration).
- **Event Management (Admin):** Create, update, soft-delete events (`deleted_at` preserves past booking history), and add seats. Enforces unique event codes (`409 Conflict` on duplicates).
- **Event Discovery:** View upcoming events and search/filter by name, venue, category, date range, and price range.
- **Ticket Booking & Cancellation:**
  - Strict whole-number ticket validation (`>= 1` and `<= seats_available`).
  - Blocks bookings for past or deleted events.
  - Snapshots `total_price` using `Decimal` / `NUMERIC(10, 2)` at booking time so later price updates never alter past receipts.
  - Prevents overselling under concurrent requests using PostgreSQL row-level locking (`SELECT ... FOR UPDATE`) and database `CHECK` constraints.
  - Owner-only cancellation before event start, restoring seats and blocking double cancellations.

## Tech Stack

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, PostgreSQL 16 (Docker), Pydantic v2, PyJWT, bcrypt, Pytest
- **Frontend:** React, TypeScript, Vite, Tailwind CSS v4

## Project Structure

```text
event-ticket-booking/
├── backend/
│   ├── app/
│   │   ├── models/       # SQLAlchemy models (User, Event, Booking)
│   │   ├── routes/       # FastAPI routers (auth, events, bookings)
│   │   ├── schemas/      # Pydantic request/response schemas
│   │   ├── services/     # Business logic layer (row locking, rules)
│   │   ├── config.py     # Environment settings
│   │   ├── database.py   # Engine & session management
│   │   ├── dependencies.py
│   │   ├── security.py   # bcrypt & JWT utilities
│   │   ├── seed.py       # Idempotent Admin bootstrap script
│   │   └── main.py       # App factory
│   └── tests/            # Pytest suite (unit, API integration, concurrency)
├── frontend/
│   └── src/
│       ├── api/          # Typed fetch client
│       ├── components/   # Navbar, BookModal, EventFormModal
│       ├── context/      # AuthContext
│       └── pages/        # AuthPage, EventsPage, MyBookingsPage
├── docker/
│   └── init-db.sql       # Creates separate test database
├── docs/
│   ├── screenshots/      # App screenshots
│   └── test-report.txt   # Pytest & coverage report
├── prompts/              # Unedited AI chat history exports
└── docker-compose.yml
```

## Local Setup & Running the Project

### Prerequisites

- Docker Desktop
- Python 3.11+
- Node.js 18+

### 1. Start PostgreSQL (Dev & Test Databases)

```bash
docker compose up -d db
```

### 2. Run the Backend

```bash
cd backend
python -m venv .venv
# Windows (PowerShell): .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

- API Docs (Swagger UI): `http://localhost:8000/docs`
- Default seeded Admin: `admin@ticketbook.com` / `AdminPassword123!`

### 3. Run the Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

- App URL: `http://localhost:5173`

### 4. Run Backend Tests

```bash
cd backend
pytest -v --cov=app --cov-report=term-missing
```

## API Endpoints

| Method   | Endpoint                    | Access | Description                          |
| :------- | :-------------------------- | :----- | :----------------------------------- |
| `POST`   | `/api/auth/register`        | Public | Register a new standard user         |
| `POST`   | `/api/auth/login`           | Public | Authenticate and receive JWT         |
| `GET`    | `/api/auth/me`              | Auth   | Get current logged-in user           |
| `POST`   | `/api/events`               | Admin  | Create a new event                   |
| `GET`    | `/api/events`               | Auth   | List all upcoming non-deleted events |
| `GET`    | `/api/events/search`        | Auth   | Search/filter events                 |
| `PUT`    | `/api/events/:id`           | Admin  | Update event details                 |
| `DELETE` | `/api/events/:id`           | Admin  | Soft-delete an event                 |
| `POST`   | `/api/events/:id/book`      | Auth   | Book tickets (`{ "tickets": 2 }`)    |
| `POST`   | `/api/events/:id/add-seats` | Admin  | Add seats (`{ "seats": 50 }`)        |
| `GET`    | `/api/bookings/me`          | Auth   | View logged-in user's bookings       |
| `POST`   | `/api/bookings/:id/cancel`  | Owner  | Cancel booking before event starts   |

## Screenshots

### Login & Registration

![Login](docs/screenshots/login.png)

![Register] (docs/screenshots/register.png)

### Events Dashboard & Search

![Events Dashboard](docs/screenshots/events-dashboard.png)

### Booking Modal

![Booking Modal](docs/screenshots/book-modal.png)

### My Bookings & Cancellation

![My Bookings](docs/screenshots/my-bookings.png)

### Admin Controls

![Admin Panel](docs/screenshots/admin-panel.png)

## Test Report

```text
=============================== tests coverage ================================
_______________ coverage: platform win32, python 3.12.4-final-0 _______________

Name                              Stmts   Miss  Cover   Missing
---------------------------------------------------------------
app\__init__.py                       0      0   100%
app\config.py                        19      0   100%
app\database.py                      14      0   100%
app\dependencies.py                  21      2    90%   24, 31
app\main.py                          23      0   100%
app\models\__init__.py                4      0   100%
app\models\booking.py                21      0   100%
app\models\event.py                  19      0   100%
app\models\user.py                   16      0   100%
app\routes\__init__.py                0      0   100%
app\routes\auth.py                   18      0   100%
app\routes\bookings.py               21      0   100%
app\routes\events.py                 26      0   100%
app\schemas\__init__.py               0      0   100%
app\schemas\auth.py                  18      0   100%
app\schemas\booking.py               26      0   100%
app\schemas\event.py                 52      3    94%   9, 11, 52
app\security.py                      19      2    89%   28-29
app\seed.py                          21     21     0%   1-33
app\services\__init__.py              0      0   100%
app\services\auth_service.py         23      0   100%
app\services\booking_service.py      55      1    98%   98
app\services\event_service.py        69      4    94%   33, 86, 110, 116
---------------------------------------------------------------
TOTAL                               485     33    93%
======================= 19 passed, 1 warning in 14.02s ========================
```

## My AI Usage

### AI Tools Used

- **Google Gemini** (chat + NotebookLM project tracker)

### How I Used AI

- **Architecture & Planning:** Used Gemini to compare backend/database options, understand trade-offs like soft-delete vs. hard-delete, PostgreSQL row-level locking (`SELECT ... FOR UPDATE`), `Decimal` price snapshots, and layered SOLID structure before writing code.
- **TDD Workflow & Implementation:** Collaborated in small vertical slices (Health → Auth → Events → Bookings → Frontend), writing failing `pytest` cases first (Red), implementing the minimal passing code (Green), and extracting shared helpers (Refactor).
- **Debugging:** Pasted real errors encountered during development—including a `pytest` collection import error, PostgreSQL's `FOR UPDATE cannot be applied to the nullable side of an outer join` error on `joinedload`, a Vite `@tailwindcss/vite` resolution issue, and Pydantic's `.local` email domain rejection—to understand the root causes and fix them cleanly.

### Reflection

Using AI within a disciplined TDD loop helped me learn unfamiliar production concepts (such as row locking, concurrency testing with `ThreadPoolExecutor`, and referential integrity via soft deletes) while building the project step-by-step. Having failing tests before implementation kept the AI's suggestions accountable and caught real database bugs early. Every AI-assisted commit includes a `Co-authored-by` trailer, and the complete, unedited chat history is stored in `prompts/`.

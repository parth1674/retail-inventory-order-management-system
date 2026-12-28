# Stockroom — Retail Inventory & Order Management System

A working portfolio/practice reconstruction of the **Retail Inventory & Order Management System** described in Parth Verma's ATS resume. It uses the exact project stack: **Python, Django, React.js, MySQL, REST APIs**. The original dashboard source/screenshot was not provided; Stockroom is a new dashboard based on the stated features and previous discussion. All sample customers, products, orders and credentials are fictional. This is a deployed portfolio reconstruction, not evidence of historical employment or an original employer deployment.

## What you can demonstrate

- Store manager login: overview, category management, product catalogue CRUD (delete = archive), customers, inventory tracking, replenishment and stock adjustment history, order creation, confirmation, completion and cancellation.
- Customer self-registration and login: create an individual non-staff account, browse active catalogue, create multi-item orders, and see only personal order history.
- A relational schema, unique SKU/email validation, positive stock checks, foreign keys, transactional order and inventory operations.
- Live dashboard values from API queries, rather than hard-coded charts.
- Django REST Framework token-based authentication and server-side role permissions.
- Automated API tests covering validations, authorization, transactions and business workflows.

## Architecture

```text
React UI (Vite) -> HTTP/JSON REST API -> Django REST Framework
                                          | serializers + permissions
                                          | services (transaction.atomic)
                                          | Django ORM
                                          v
                                     MySQL (InnoDB)
```

Production-intended database: **MySQL 8.x**. SQLite is an explicit local demo/test mode for convenience, not a replacement for the resume's database.

## Option A — exact resume stack (Windows)

Install Python 3.12+, Node.js 22+, and MySQL 8.x (or Docker Desktop). Run commands from the extracted `retail-inventory` directory. In PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item backend\.env.example backend\.env
```

### 1. Set up MySQL

**Docker Desktop (simplest reproducible MySQL 8.4):**

```powershell
docker compose up -d mysql
docker compose ps
```

Wait until the database is healthy. If port 3306 is already occupied, stop the other server or map a different host port and set DB_PORT accordingly.

**Existing MySQL installation (instead of Docker):** start MySQL; as the DB administrator, run these in MySQL Workbench or mysql CLI:

```sql
CREATE DATABASE IF NOT EXISTS retail_inventory CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'retail_user'@'localhost' IDENTIFIED BY 'retail_password';
GRANT ALL PRIVILEGES ON retail_inventory.* TO 'retail_user'@'localhost';
GRANT ALL PRIVILEGES ON test_retail_inventory.* TO 'retail_user'@'localhost';
FLUSH PRIVILEGES;
```

Update `backend/.env` for your own existing account and server. Local Docker credentials are development-only; never expose them. If you use XAMPP, first verify its installed database is a Django 5.2-supported MySQL/MariaDB version (MariaDB 10.5+). A MySQL 8 installation is the best match for the resume.

### 2. Backend: migrate, populate, run

```powershell
cd backend
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py seed_demo
..\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Keep the backend terminal open. Seed command is intentionally one-time; it refuses to overwrite existing records.

### 3. Frontend (second PowerShell terminal, project root)

```powershell
cd frontend
npm ci
npm run dev
```

Open **http://localhost:5173**. Vite forwards `/api` to Django at port 8000. If another process occupies 5173, use the printed URL and add its origin in CORS if communicating directly.

| Account | Username | Password |
|---|---|---|
| Store manager | manager | RetailDemo123! |
| Customer | customer | RetailDemo123! |

For learning only. The local app has no production-grade identity lifecycle (password reset, signup, etc.); use new credentials, HTTPS, rate limits and protected secrets for any real deployment.

### 4. Run automated tests

From `backend` with MySQL running:

```powershell
..\.venv\Scripts\python.exe manage.py test
```

Django creates a temporary `test_retail_inventory` database. For Docker, grant the test database permission as root first if needed:
```powershell
docker compose exec mysql mysql -uroot -p
```
Enter the local root password shown in docker-compose.yml, then run `GRANT ALL PRIVILEGES ON test_retail_inventory.* TO 'retail_user'@'%';` and `EXIT;`. **Never run invasive tests against production**; Django uses its own temporary database. Alternatively use SQLite test mode:

```powershell
$env:DB_ENGINE = "sqlite"
..\.venv\Scripts\python.exe manage.py test
Remove-Item Env:DB_ENGINE
```

## Option B — quick practice without MySQL server

This convenience mode uses the same Django APIs and React frontend, but SQLite. It is not the exact MySQL environment. From project root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend
npm ci
npm run build
cd ..
.\.venv\Scripts\python.exe preview.py
```

Open **http://127.0.0.1:5173** and use the demo login. The integrated preview serves the bundled React assets with Django, so only one browser port is required. Preview uses local-only settings and must not be used as a production server. A SQLite file is created on first start.

On macOS/Linux, replace Windows Python paths with `.venv/bin/python` and use `cp backend/.env.example backend/.env`.

## Demo walkthrough

1. Sign in as manager. Note stock quantities and sales dashboard.
2. Create a category; add a new product with SKU, price, opening stock = 10, reorder level = 3.
3. Search by SKU. Try adding the same SKU; backend rejects it.
4. Create a customer or select an existing customer. Create an order for 2 units; inventory becomes 8 and order history contains the new order.
5. Try an order for 9 units; validation rejects it, leaving stock unchanged.
6. Open existing order, confirm it; then cancel it. Stock returns to 10. History shows negative order and positive cancellation movement.
7. Sign out and enter customer mode. Create a personal order; customer sees only personal orders and cannot call management endpoints.
8. Explain how a normalized table schema and transactional service design protect consistency.

## Project structure

```
retail-inventory/
├── backend/
│   ├── config/                 # Django settings, URLs, WSGI, local preview
│   ├── inventory/
│   │   ├── models.py           # relational entities, DB constraints
│   │   ├── serializers.py      # API validation, representation
│   │   ├── services.py         # atomic business workflows
│   │   ├── views.py            # HTTP endpoints, permissions, dashboard aggregates
│   │   ├── tests.py            # API functional tests
│   │   ├── migrations/         # repeatable DB schema version
│   │   └── management/commands/seed_demo.py
│   ├── manage.py
│   └── .env.example
├── frontend/
│   ├── src/main.jsx            # reusable React components and screen flows
│   ├── src/api.js              # shared REST API client
│   ├── src/styles.css
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
├── docs/
├── docker-compose.yml
├── requirements.txt
└── preview.py
```

## Documentation

- [SDLC_PLAN.md](docs/SDLC_PLAN.md) — business problem, users, requirements, backlog, design, implementation, verification and maintenance.
- [DATABASE_AND_API.md](docs/DATABASE_AND_API.md) — ERD, table design, normalization, APIs and sample SQL.
- [INTERVIEW_PREPARATION.md](docs/INTERVIEW_PREPARATION.md) — project-specific short interview answers and walkthrough.
- [TEST_REPORT.md](docs/TEST_REPORT.md) — executed checks, expected behavior and known limitations.

## Live Deployment

- Frontend: https://stockroom-retail.vercel.app/
- Backend: Railway (Django REST Framework)
- Database: Railway MySQL
- Application Server: Gunicorn
- Version Control: Git and GitHub

### Production Architecture

React.js (Vercel)
    -> HTTPS REST API
    -> Django REST Framework (Railway)
    -> Django ORM
    -> MySQL (Railway Private Network)

### Customer account registration

New visitors can select **Create an account** on the sign-in screen, register with a unique username and email, and then sign in as a customer. Signup creates a Django user and linked customer profile in one transaction. Manager privileges cannot be requested through signup. Existing manager and customer demo accounts and all order workflows remain unchanged.

This public portfolio demo does not verify email addresses, send password-reset emails or accept payments or deliveries. Use fictional names and test email addresses. Registration has basic per-IP throttling; review abuse controls and identity verification before using it for real customers.

API: `POST /api/auth/register/` with `name`, `username`, `email` and `password` (at least 12 characters). No database migration is needed for registration because the existing User and Customer models support this relationship.

### Production Verification

- User authentication
- Role-based access control
- Product creation and duplicate SKU validation
- Order creation and automatic stock deduction
- Order cancellation and stock restoration
- Insufficient stock validation
- Database persistence

### Security Configuration

- Environment-based configuration
- Django DEBUG disabled in production
- Restricted allowed hosts and CORS origins
- Token-based authentication
- Separate production credentials
- Sensitive environment files excluded from Git

This is a deployed portfolio demonstration using fictional
retail data, not an employer's production system.

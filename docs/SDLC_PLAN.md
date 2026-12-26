# SDLC plan — Retail Inventory & Order Management System

## 1. Requirements analysis

**Business problem:** retail product and stock data maintained manually or across spreadsheets can become duplicated and inconsistent. Store staff need a single source of truth to determine available units, process orders, avoid overselling, and track low-stock items.

**Goal:** one web application with catalogue, stock, customer, order and audit workflows. No payment gateway, shipping, supplier procurement, multi-warehouse support or real PII in scope.

| Persona | Need | Acceptance criterion |
|---|---|---|
| Store manager | Manage catalogue | Can create and edit items; duplicate SKU rejected; archive doesn't delete old orders. |
| Store manager | Track inventory | Quantity and reorder level visible; every stock adjustment recorded. |
| Store manager | Process orders | Multi-item order validates current stock, reserves it, updates order status. |
| Store manager | Track customers | Can add/edit customer contacts; unique email. |
| Customer | Browse and order | Sees active catalogue and own order history only. |
| Both | Reliable data | API rejects invalid input; stock cannot become negative. |

### Non-functional requirements
- Authorization enforced by API, not just hidden buttons.
- Decimal pricing; server calculates order total, snapshots unit price.
- Consistency through atomic transactions, row locks on MySQL and relational constraints.
- Reusable frontend components, modular backend responsibilities, environment-based settings.
- Demo local data, clear error messages, responsive layout, repeatable DB migrations.
- Scope: small-scale portfolio MVP; pagination, production deployment and load testing are future hardening.

## 2. Planning / proposed Agile backlog

This is a suggested sprint plan for the practice build, not a retrospective claim about an employer's development process.

| Sprint | Story | Main deliverables | Definition of done |
|---|---|---|---|
| 1 | Establish project and accounts | Django, React, MySQL, migrations, token login | Successful migration; manager and customer login; permission tests |
| 2 | Manage catalogue | Categories, product CRUD, SKU check, product search | Create/edit/archive; duplicate validation |
| 3 | Manage inventory | 1:1 stock, reorder level, adjustments, movements | Stock cannot become negative; auditable changes |
| 4 | Process orders | Customers, order lines, transaction and status rules | Create, fail on insufficient stock, cancel restores stock once |
| 5 | Reporting and UI | Dashboard, responsive screens, functional tests, documentation | Dashboard reflects API data, frontend build passes, tests pass |

For a feature request: clarify acceptance criteria, inspect the existing module/API/schema, identify changes, create a feature branch, implement and test, review, merge, deploy and monitor.

## 3. Design

Three layers: React presentation, DRF/Django application, MySQL relational data. Views handle requests and permissions, serializers handle input and output, services handle multi-table business logic and transactions, models enforce persistence and constraints.

### Order state machine

```mermaid
stateDiagram-v2
  [*] --> PENDING: Order created; reserve stock
  PENDING --> CONFIRMED
  CONFIRMED --> COMPLETED
  PENDING --> CANCELLED: Restore stock
  CONFIRMED --> CANCELLED: Restore stock
  COMPLETED --> [*]
  CANCELLED --> [*]
```

### Example: create order

```mermaid
sequenceDiagram
 participant UI as React
 participant API as Django REST API
 participant S as Order service
 participant DB as MySQL
 UI->>API: POST /api/orders/ (customer_id, items)
 API->>API: Authenticate + validate
 API->>S: create_order(customer, lines)
 S->>DB: Begin atomic transaction; SELECT stock FOR UPDATE
 S->>DB: Read prices; validate availability
 alt sufficient stock
 S->>DB: Insert order and order items
 S->>DB: Update stock and append movements
 S->>DB: Commit
 S-->>API: Order
 API-->>UI: 201 + order JSON
 else unavailable
 S->>DB: Rollback
 API-->>UI: 400 validation error
 end
```

## 4. Implementation

- Backend: Python/Django, Django REST Framework, MySQL via PyMySQL; migrations checked into source.
- Frontend: React, Vite, CSS and Lucide icons. Shared API client uses token header.
- Version control workflow: start a local Git repository, commit initial baseline, create feature branches, commit logically, push to your own remote, request review if collaborating. Do not imply reviews took place if working alone.

Example:
```bash
git init
git add .
git commit -m "Initialize retail inventory project"
git switch -c feature/stock-adjustments
# edit code and run tests
git add backend frontend
git commit -m "Add stock adjustment workflow"
git switch main
git merge feature/stock-adjustments
```
If default branch is master, substitute the actual branch name or run git branch -M main first.

## 5. Testing and release

- Run migrate/check/test on an isolated DB; run npm build.
- Execute end-to-end walkthrough in README.
- Test browser UI on desktop/mobile, invalid input, insufficient stock and non-admin actions.
- Before any production release: verify MySQL concurrency with two simultaneous requests, audit credentials/permissions, add rate limiting, pagination, deployment configuration and backups.
- Deploy frontend static build and Django API to an appropriate host; use managed MySQL, private networking, TLS and separate credentials. Keep migrations reversible and review release logs.

## 6. Maintenance

Observe errors and stock anomalies, reproduce issues, inspect API response and DB state, isolate root cause, add regression tests and fix in a feature branch. Review low stock thresholds and audit trail. Future stories: real-time analytics, supplier orders, multi-warehouse, customer registration and secure password/token lifecycle.

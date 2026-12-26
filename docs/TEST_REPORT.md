# Verification report

## Executed checks
- Django 5.2 system checks with MySQL settings: passed (settings/driver validation; no live DB connection).
- Django schema migration generation and SQLite migration: passed.
- Automated Django REST API tests using SQLite: 16/16 passed.
- React Vite production build: passed.
- Browser smoke test of integrated Django + React demo with SQLite: manager login, dashboard aggregation, create product (Demo Keyboard, opening stock 10), create 2-unit order at ₹999 each, total ₹1,998 and inventory becomes 8, customer login and personal-only order list. Visual dashboard inspected on desktop.
- Demo records created during browser QA are not packed in source. A fresh seed produces the standard fictional sample set.

## Functional test coverage

| Test | Expected result |
|---|---|
| Token login | Manager receives token and role |
| Unauthenticated request | 401 |
| Product creation | Initial stock and first stock movement recorded |
| Duplicate SKU | 400 |
| Duplicate email | 400 |
| Valid order | 201; total calculated and stock decremented |
| Insufficient stock | 400; no order and unchanged stock |
| Multi-line rollback | No order or stock mutation if any line fails |
| Repeated product line | 400 |
| Repeated cancellation | Stock restored once only |
| Invalid order transition | 400 |
| Stock adjustment | Prevent negative stock; valid adjustment recorded |
| Customer authorization | Customer can see only own orders; admin API blocked |
| Product archive | Historical items kept, cannot order archived product |
| Dashboard | Live aggregation and seven daily buckets |
| Search | Returns matching products |

## Limits of this verification

- No MySQL server was available in the execution environment. The exact-stack setup defaults to MySQL, and a Docker Compose MySQL 8.4 configuration, migrations, and Windows instructions are supplied. Running integration tests on MySQL, especially simultaneous orders, remains required before claiming MySQL runtime validation.
- No production deployment has been performed; Sites hosting cannot directly run a Python Django server with a raw MySQL database connection.
- UI inspected in the managed desktop browser; responsive CSS is included but full mobile-device and accessibility testing were not performed.
- Portfolio MVP, not a hardened production system. No payment, shipping, password reset, real customer signup, pagination or operational monitoring; demo login uses publicly documented fictional accounts. All non-cancelled orders are represented as order value, not recognized accounting revenue.

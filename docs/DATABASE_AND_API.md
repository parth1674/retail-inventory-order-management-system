# Database and API reference

## ER diagram (logical)

```mermaid
erDiagram
  CATEGORY ||--o{ PRODUCT : classifies
  PRODUCT ||--|| STOCK : has
  CUSTOMER ||--o{ ORDER : places
  ORDER ||--|{ ORDER_ITEM : contains
  PRODUCT ||--o{ ORDER_ITEM : ordered_as
  STOCK ||--o{ STOCK_MOVEMENT : records
  ORDER o|--o{ STOCK_MOVEMENT : generates
  AUTH_USER o|--o| CUSTOMER : login_profile
```

| Table (Django-generated) | Key fields | Relationships / constraints |
|---|---|---|
| inventory_category | id PK, name | unique name |
| inventory_product | id PK, sku, name, category_id, price, description, active | unique SKU; category FK; nonnegative price |
| inventory_stock | id PK, product_id, quantity, reorder_level | product_id unique FK (1:1), nonnegative stock |
| inventory_customer | id PK, user_id optional, name, email, phone, city | unique email and optional one-to-one auth user |
| inventory_order | id PK, customer_id, status, total, created_at | customer FK, indexes on date and status/date |
| inventory_orderitem | id PK, order_id, product_id, quantity, unit_price | unique order/product pair, qty > 0, price snapshot |
| inventory_stockmovement | id PK, stock_id, order_id optional, delta, balance, kind, note | stock FK and optional order FK; audit history |

**One-to-many:** One customer can place many orders; each order references a single customer via customer_id. One order has several order items. Products and orders are effectively many-to-many through order items.

**Normalization:** 1NF atomic fields; 2NF product name and price master data are not repeated in each order record; 3NF category and customer are separate entities, referenced through FKs. Unit price on order items is a deliberate historical snapshot. Order total and stock balance are deliberate derived/maintained values, changed transactionally; not every value needs to be computed repeatedly.

**Duplicacy handling:** PK handles row identity, UNIQUE on SKU/email and order+product pair; serializer trims/uppercases SKU and normalizes customer email; constraints last line of defense against concurrent duplicate inserts. Foreign keys preserve referential integrity, not duplicate prevention by themselves.

**Query optimization:** use select_related for single-valued relations, prefetch_related for order lines, index SKU/name/order dates/status, aggregate counts and sales in the database. Dashboard performs a single conditional aggregation query for 7 daily sales buckets. For large datasets add pagination and use EXPLAIN on real MySQL data; no benchmark claims.

## REST API

Base URL in local backend: `http://127.0.0.1:8000/api/`. Login returns a token. Pass `Authorization: Token <token>` on following requests. All JSON request bodies require Content-Type application/json.

| Method + endpoint | Access | Purpose |
|---|---|---|
| GET /health/ | public | Service liveness (not DB readiness) |
| POST /auth/login/ | public | Validate username/password, issue token |
| GET /auth/me/ | authenticated | Current identity and role |
| POST /auth/logout/ | authenticated | Revoke account token |
| GET /dashboard/ | manager | Aggregates, 7-day sales, status counts and alerts |
| GET /categories/ | authenticated | List categories |
| POST /categories/ | manager | Create category |
| PATCH/DELETE /categories/:id/ | manager | Update/delete empty category |
| GET /products/?search=mouse&category=1 | authenticated | Filter catalogue; customer sees active only |
| POST /products/ | manager | Create product + initial stock |
| GET/PATCH/DELETE /products/:id/ | manager (GET customer allowed for active) | Read/edit/archive |
| GET /stock/ | manager | Inventory list, optional state=low/out |
| POST /stock/:id/adjust/ | manager | Signed stock delta, reason |
| PATCH /stock/:id/threshold/ | manager | Change reorder level |
| GET /movements/?stock=1 | manager | Latest 100 movements |
| GET/POST /customers/ | manager | List/create customers |
| GET/PATCH/DELETE /customers/:id/ | manager | Retrieve/edit/delete only without orders |
| GET /orders/?status=PENDING | authenticated | Manager all orders; customers own orders |
| POST /orders/ | authenticated | Place order; reserve inventory |
| GET /orders/:id/ | authenticated | Read permitted order |
| PATCH /orders/:id/status/ | manager | Allowed status transition |

### Example request / response

```json
POST /api/products/
{"sku":"EL-1004","name":"USB Keyboard","category":1,"price":"999.00","initial_stock":10,"initial_reorder_level":3}
```
201 Created. Returned product has quantity 10 and a stock_id.

```json
POST /api/orders/
{"customer_id":1,"items":[{"product_id":14,"quantity":2}]}
```
201 Created. Order total 1998.00, pending status; stock becomes 8. IDs are illustrative; use IDs from the application. Customer login omits customer_id; the server determines the linked customer. If unavailable, 400; nothing changes.

```json
PATCH /api/orders/15/status/
{"status":"CANCELLED"}
```
200 OK if pending/confirmed; inventory restored once.

```json
POST /api/stock/14/adjust/
{"delta":5,"note":"New shipment"}
```
200 OK. Quantity increases by 5 and movement is recorded.

### SQL examples using actual table names

```sql
-- Join customers and orders
SELECT c.name, o.id, o.status, o.total
FROM inventory_customer c
INNER JOIN inventory_order o ON o.customer_id = c.id;

-- Customers with no orders
SELECT c.id, c.name
FROM inventory_customer c
LEFT JOIN inventory_order o ON o.customer_id = c.id
WHERE o.id IS NULL;

-- Reorder candidates
SELECT p.sku, p.name, s.quantity, s.reorder_level
FROM inventory_product p JOIN inventory_stock s ON p.id=s.product_id
WHERE p.active=1 AND s.quantity <= s.reorder_level;

-- Second-highest distinct product price
SELECT MAX(price) FROM inventory_product
WHERE price < (SELECT MAX(price) FROM inventory_product);

-- Top-selling products; exclude cancelled orders
SELECT p.name, SUM(i.quantity) AS units
FROM inventory_orderitem i JOIN inventory_product p ON p.id=i.product_id
JOIN inventory_order o ON o.id=i.order_id
WHERE o.status <> 'CANCELLED'
GROUP BY p.id,p.name ORDER BY units DESC;
```

## Concurrency and failure behavior

MySQL / InnoDB: the atomic service obtains write locks on requested stock rows in stable order. After a competing order commits, a waiting transaction rechecks locked quantities before decrementing. Stock adjustment also takes a stock-row lock. When cancelling, lock the order then its stock rows, check status and restore quantities once. If any validation or DB operation fails, atomic rolls back writes. The SQLite quick preview is not evidence of MySQL row-lock behavior; run concurrency tests using the MySQL deployment before claiming that scenario is empirically verified.

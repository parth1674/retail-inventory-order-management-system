# Retail inventory — Interview preparation

This project was reconstructed as a working practice implementation on the basis of the ATS resume. Study it, run it and explain what you actually implement and verify. Do not claim this newly built project was previously used at an employer, had real customers, or produced measured business outcomes unless you can substantiate that independently.

## 1. Tell me about this project.
"It is a Retail Inventory and Order Management System designed to manage product catalogues, stock levels, customer records and orders through one platform. It has a store manager role for managing the catalogue, inventory and orders, and a customer role to browse products and place orders. The stack is Python, Django REST Framework, React.js and MySQL."

## 2. Main business problem?
"Manual and disconnected stock management can lead to incorrect stock data, duplicate records and overselling. The system centralizes catalogue and order information, validates available stock and keeps inventory in sync with order actions."

## 3. Who are the users?
"Store managers manage products, categories, inventory, customers and order statuses. Customers see active products, place orders and track their own orders. The backend enforces role-based access."

## 4. Major modules?
"Authentication and permissions, categories and product management, inventory and stock movements, customer management, order management, and dashboard reporting."

## 5. What was your major contribution?
Adapt this to hands-on work after you run and modify the project:
"I worked on Django REST API endpoints, validation, relational models and inventory/order business logic. I also integrated these APIs with React and wrote tests to check stock adjustments, duplicate SKUs and order workflows."
Be prepared to open the actual relevant files and explain code; don't claim the AI-generated implementation as unassisted work.

## 6. What is your architecture?
"Three-tier architecture: React is the presentation layer, Django and Django REST Framework are the application layer, and MySQL is the database. React sends HTTP requests and receives JSON. Django authenticates the request, validates input in serializers, handles business logic in services, and accesses the database using its ORM."

## 7. Development workflow?
"I first understand the requirements and acceptance criteria, then break the feature down and inspect the codebase and data model. I create a separate Git branch, implement the backend and frontend, write tests, validate API behavior, then commit changes. In a collaborative team I raise a pull request, address review feedback, merge and verify the deployment."
If you did not actually take part in PR review or sprints, describe those steps as the intended workflow, not historical experience.

## 8. Add a feature: search by product category.
"First clarify whether the user wants exact category match, SKU and name searches and how inactive products should appear. Inspect ProductViewSet, Product models and React table. Add an API filter based on category_id, build the category filter dropdown, test matching/nonmatching data and customer visibility, then commit and review."
Try changing the UI to call the existing API server filtering endpoint; currently search also filters the loaded small catalogue client-side.

## 9. Foreign key?
"A foreign key references a key in a related table. Customer ID is the primary key in Customers and a foreign key in Orders. One customer can have many orders but each order belongs to one customer."

## 10. Duplicacy and normalization?
"I use primary keys, unique constraints on SKU and email, and backend validation. Normalization separates entities into related tables to reduce repeated data and update anomalies. Customers and products aren't repeated within an order master; order items reference both order and product. I retain the unit price snapshot intentionally to preserve order history."

## 11. What happens on order creation?
"React submits product IDs and quantities to the REST API. Django validates them and the user's access. The transactional order service locks stock rows in MySQL, checks availability, calculates totals using stored prices, creates the order and order items, decrements stock, and appends movement records. If a step fails, changes roll back. Django returns a JSON response and the frontend reloads live data."

## 12. What if two customers buy the last product simultaneously?
"On MySQL, the service is designed to obtain SELECT FOR UPDATE locks within transaction.atomic. The second transaction waits until the first completes and then checks current stock; insufficient stock is rejected. SQLite does not offer the same row-lock semantics, so I would verify concurrency specifically on MySQL before deployment."

## 13. Why not delete products?
"Archiving preserves referential integrity and historical orders. A product remains referenced by historical order items but is no longer available for new customer orders."

## 14. How do you optimize queries?
"Use select_related for product-category/stock and order-customer joins, prefetch_related for order items/products, and indexes on common search/filter keys. Use database aggregations instead of fetching every row to sum in Python. I would use EXPLAIN and benchmark real datasets before reporting performance improvements."

## 15. Testing and debugging?
"I test positive and negative API paths: duplicate SKU, invalid email, insufficient stock, stock adjustment, order status transitions, and customer permissions. For a bug, I reproduce it, inspect the request/response and logs, identify the issue in serializer/service/model, fix it, and run regression tests."

### Code you should be able to explain

| File | Interview subject |
|---|---|
| backend/inventory/models.py | PK/FK, normalization, constraints, indexes |
| backend/inventory/serializers.py | validation and JSON |
| backend/inventory/services.py | atomic transactions, stock locks, status transitions |
| backend/inventory/views.py | REST endpoints, permissions, optimized queries |
| backend/inventory/tests.py | functional testing |
| frontend/src/api.js | HTTP requests and token |
| frontend/src/main.jsx | reusable React components, state and effects |
| backend/inventory/management/commands/seed_demo.py | fictional repeatable demo data |

### Practice exercises

1. Explain product creation from form to MySQL row without notes.
2. Add a new category and product by UI, then use Django shell / SQL to verify rows.
3. Add a feature branch that introduces a date range filter for order history, with a test.
4. Write a SQL query for customers who have never placed an order.
5. Explain the difference between authentication and authorization.
6. Make order creation fail for two lines where one lacks stock. Verify no rows changed.
7. Run the test suite on a local MySQL database.

-- ============================================================
-- Lecture 11 — Part 2: the data warehouse demo, complete, in DuckDB
--
-- Everything the notebook's Part 2 does, in one script: load (2.1),
-- transform (2.2), and "as of when?" (2.3), including the return in the shop.
--
-- Run it from the lecture_11/ folder, after ./setup.sh:
--     duckdb
--     .read warehouse-demo.sql
-- or in one go:   duckdb -c ".read warehouse-demo.sql"
--
-- The shop's database: $LECTURE11_DSN if it's set (as for setup.sh),
-- otherwise postgresql://postgres:postgres@localhost:5432/lecture11.
-- The warehouse is one file: files/warehouse_demo.duckdb. The script can be
-- run again: it replaces the warehouse tables and undoes its changes to the shop at the end.
-- Outputs below: PostgreSQL 18, DuckDB 2.0.1 (loaded_at is your own time).
-- Explanations: part-2-warehouse.md.
-- ============================================================

-- ---- 0. DuckDB's extension for reading PostgreSQL (downloads once) ----
INSTALL postgres;
LOAD postgres;


-- ============================================================
-- 2.1 Load: copy the tables as they are (E + L)
-- ============================================================

-- The source, read-only: the load must never change the shop's data.
ATTACH coalesce(nullif(getenv('LECTURE11_DSN'), ''),
                'postgresql://postgres:postgres@localhost:5432/lecture11')
    AS shop (TYPE postgres, READ_ONLY);

-- The warehouse: one DuckDB file, created if it doesn't exist.
ATTACH 'files/warehouse_demo.duckdb' AS warehouse;

-- Which databases does DuckDB see now?
SELECT database_name, type
FROM duckdb_databases()
WHERE NOT internal
ORDER BY database_name;
--  database_name | type
--  memory        | duckdb
--  shop          | postgres
--  warehouse     | duckdb

-- E + L: copy four tables exactly as they are, plus the time of the copy.
-- SELECT *, no WHERE, no joins: deciding what "a sale" is happens later, in one view.
CREATE SCHEMA IF NOT EXISTS warehouse.raw;
CREATE OR REPLACE TABLE warehouse.raw.orders      AS SELECT *, now() AS loaded_at FROM shop.orders;
CREATE OR REPLACE TABLE warehouse.raw.order_items AS SELECT *, now() AS loaded_at FROM shop.order_items;
CREATE OR REPLACE TABLE warehouse.raw.products    AS SELECT *, now() AS loaded_at FROM shop.products;
CREATE OR REPLACE TABLE warehouse.raw.customers   AS SELECT *, now() AS loaded_at FROM shop.customers;

-- What arrived? Compare with the source: 600 orders, 965 lines.
SELECT table_name, estimated_size AS rows
FROM duckdb_tables()
WHERE database_name = 'warehouse' AND schema_name = 'raw'
ORDER BY table_name;
--  table_name  | rows
--  customers   |   30
--  order_items |  965
--  orders      |  600
--  products    |   37


-- ============================================================
-- 2.2 Transform: raw -> staging -> marts (views inside the warehouse)
-- ============================================================

-- staging: one cleaned view per source table. Rename to one style, pick the columns;
-- no joins, no WHERE, no business rules: every order is still there (dbt's convention).
CREATE SCHEMA IF NOT EXISTS warehouse.staging;
CREATE OR REPLACE VIEW warehouse.staging.stg_orders AS
SELECT orderID AS order_id, customerID AS customer_id, orderDate AS order_date,
       channel, status, orderTotal AS order_total
FROM warehouse.raw.orders;
CREATE OR REPLACE VIEW warehouse.staging.stg_order_items AS
SELECT orderID AS order_id, productID AS product_id, quantity, lineTotal AS line_total
FROM warehouse.raw.order_items;
CREATE OR REPLACE VIEW warehouse.staging.stg_products AS
SELECT productID AS product_id, productName AS product_name, category
FROM warehouse.raw.products;
CREATE OR REPLACE VIEW warehouse.staging.stg_customers AS
SELECT customerID AS customer_id, city
FROM warehouse.raw.customers;

-- marts: the joins and the business rules, and what dashboards read.
-- fct_sales = one row per sold line. "completed only" is the definition of a sale,
-- written once, here (like the view sales in Lecture 10's 2.2).
CREATE SCHEMA IF NOT EXISTS warehouse.marts;
CREATE OR REPLACE VIEW warehouse.marts.fct_sales AS
SELECT o.order_id, o.order_date, o.channel, c.city, p.category, p.product_name,
       i.quantity, i.line_total
FROM warehouse.staging.stg_orders o
JOIN warehouse.staging.stg_order_items i USING (order_id)
JOIN warehouse.staging.stg_products    p USING (product_id)
JOIN warehouse.staging.stg_customers   c USING (customer_id)
WHERE o.status = 'completed';
CREATE OR REPLACE VIEW warehouse.marts.revenue_by_category AS
SELECT category, count(DISTINCT order_id) AS orders, sum(line_total) AS revenue
FROM warehouse.marts.fct_sales
GROUP BY category;

-- What the dashboard would show:
SELECT * FROM warehouse.marts.revenue_by_category ORDER BY revenue DESC LIMIT 5;
--  category | orders | revenue
--  Laptops  |     46 | 53412.00
--  Phones   |     38 | 25991.90
--  Audio    |     70 | 19038.90
--  Tablets  |     25 | 11753.30
--  Monitors |     32 | 11718.20

-- One order, followed through the layers: the names change, the money doesn't.
SELECT orderID, status, orderTotal FROM warehouse.raw.orders WHERE orderID = 1001;
--  orderID |  status   | orderTotal
--     1001 | completed |     211.65
SELECT order_id, status, order_total FROM warehouse.staging.stg_orders WHERE order_id = 1001;
--  order_id |  status   | order_total
--      1001 | completed |      211.65
SELECT order_id, category, city, line_total FROM warehouse.marts.fct_sales WHERE order_id = 1001;
--  order_id | category |  city  | line_total
--      1001 | Audio    | Gyumri |     211.65


-- ============================================================
-- 2.3 As of when? A copy is as fresh as its last load
-- ============================================================

-- Shop vs warehouse, right after the load. Is the copy complete?
SELECT 'after the load' AS moment,
       (SELECT sum(orderTotal) FROM shop.orders WHERE status = 'completed')            AS shop_revenue,
       (SELECT sum(orderTotal) FROM warehouse.raw.orders WHERE status = 'completed') AS warehouse_revenue,
       (SELECT max(loaded_at) FROM warehouse.raw.orders)                             AS loaded_at;
--      moment     | shop_revenue | warehouse_revenue | loaded_at
--  after the load |    157078.41 |         157078.41 | (your time)

-- A customer returns order 1542 (a laptop, 1,870.00). The notebook does this from a
-- second PostgreSQL connection; here a second, writable ATTACH of the same database
-- plays the colleague. The warehouse load itself still uses the read-only "shop".
ATTACH coalesce(nullif(getenv('LECTURE11_DSN'), ''),
                'postgresql://postgres:postgres@localhost:5432/lecture11')
    AS shop_colleague (TYPE postgres);
UPDATE shop_colleague.orders SET status = 'returned' WHERE orderID = 1542;

-- Does the warehouse know about the return?
SELECT 'order 1542 returned' AS moment,
       (SELECT sum(orderTotal) FROM shop.orders WHERE status = 'completed')            AS shop_revenue,
       (SELECT sum(orderTotal) FROM warehouse.raw.orders WHERE status = 'completed') AS warehouse_revenue,
       (SELECT max(loaded_at) FROM warehouse.raw.orders)                             AS loaded_at;
--        moment        | shop_revenue | warehouse_revenue
--  order 1542 returned |    155208.41 |         157078.41      <- they disagree, with no error

-- The next load, incremental: copy only the orders (and lines) whose id the
-- warehouse doesn't have yet. Fast, and common.
INSERT INTO warehouse.raw.orders
SELECT *, now() FROM shop.orders
WHERE orderID NOT IN (SELECT orderID FROM warehouse.raw.orders);
INSERT INTO warehouse.raw.order_items
SELECT *, now() FROM shop.order_items
WHERE orderID NOT IN (SELECT orderID FROM warehouse.raw.order_items);
-- (0 rows copied: 1542 isn't new, it changed)

SELECT 'after the incremental load' AS moment,
       (SELECT sum(orderTotal) FROM shop.orders WHERE status = 'completed')            AS shop_revenue,
       (SELECT sum(orderTotal) FROM warehouse.raw.orders WHERE status = 'completed') AS warehouse_revenue,
       (SELECT max(loaded_at) FROM warehouse.raw.orders)                             AS loaded_at;
--            moment           | shop_revenue | warehouse_revenue
--  after the incremental load |    155208.41 |         157078.41      <- still wrong; loaded_at unchanged

-- A full reload of the orders: empty the copy, load the whole table again,
-- in one transaction, so no one ever reads an empty table.
BEGIN;
DELETE FROM warehouse.raw.orders;
INSERT INTO warehouse.raw.orders SELECT *, now() FROM shop.orders;
COMMIT;

SELECT 'after a full reload' AS moment,
       (SELECT sum(orderTotal) FROM shop.orders WHERE status = 'completed')            AS shop_revenue,
       (SELECT sum(orderTotal) FROM warehouse.raw.orders WHERE status = 'completed') AS warehouse_revenue,
       (SELECT max(loaded_at) FROM warehouse.raw.orders)                             AS loaded_at;
--        moment        | shop_revenue | warehouse_revenue
--  after a full reload |    155208.41 |         155208.41      <- agree again, loaded_at moved on

-- The dashboard's mart follows: Laptops 46 -> 45 orders, 53,412.00 -> 51,542.00.
SELECT * FROM warehouse.marts.revenue_by_category WHERE category = 'Laptops';
--  category | orders | revenue
--  Laptops  |     45 | 51542.00

-- The reload copied 600 orders to fix one. To copy only what changed, the shop must
-- record when a row changed: a column updated_at. (A real shop has it from the start
-- and sets it on every change; here it is added for the demo and removed at the end.)
ALTER TABLE shop_colleague.orders ADD COLUMN updated_at TIMESTAMPTZ;

-- The return was a mistake: order 1542 is completed again.
UPDATE shop_colleague.orders SET status = 'completed', updated_at = now() WHERE orderID = 1542;
CALL postgres_clear_cache();      -- the shop's table has a new column: look again

-- MERGE (an upsert): take the orders changed since the last load; update the ones
-- the warehouse has, insert the ones it doesn't.
MERGE INTO warehouse.raw.orders AS w
USING (SELECT * EXCLUDE (updated_at), now() AS loaded_at
       FROM shop.orders
       WHERE updated_at > (SELECT max(loaded_at) FROM warehouse.raw.orders)) AS s   -- changed since the last load
ON w.orderID = s.orderID
WHEN MATCHED     THEN UPDATE      -- we have this order: overwrite it
WHEN NOT MATCHED THEN INSERT      -- a new order: add it
RETURNING merge_action, orderID, status, orderTotal;
--  merge_action | orderID |  status   | orderTotal
--  UPDATE       |    1542 | completed |    1870.00      <- one row, not 600

SELECT 'after the MERGE' AS moment,
       (SELECT sum(orderTotal) FROM shop.orders WHERE status = 'completed')            AS shop_revenue,
       (SELECT sum(orderTotal) FROM warehouse.raw.orders WHERE status = 'completed') AS warehouse_revenue,
       (SELECT max(loaded_at) FROM warehouse.raw.orders)                             AS loaded_at;
--      moment      | shop_revenue | warehouse_revenue
--  after the MERGE |    157078.41 |         157078.41

-- MERGE trusts the shop to set updated_at on every change, and never sees a deleted
-- order. Change data capture (CDC) reads the database's log of changes, deletes too.
-- A small table can simply be reloaded in full.


-- ============================================================
-- Reset: remove the demo's column. Both sides are at 157,078.41 again.
-- ============================================================
ALTER TABLE shop_colleague.orders DROP COLUMN updated_at;

DETACH shop_colleague;
DETACH shop;
DETACH warehouse;

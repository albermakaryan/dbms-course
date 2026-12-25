-- ============================================================
-- Lecture 11 — Part 2: A small data warehouse (ELT)
-- DuckDB. Run from the lecture_11/ folder:   duckdb
--   then   .read steps/01-warehouse.sql
-- DuckDB plays the warehouse here: one file, files/warehouse.duckdb.
-- (Snowflake, BigQuery, Redshift, Databricks do the same at company scale.)
-- ============================================================

-- ---- 2.1 Load: two databases, the shop's (source) and the warehouse ----
INSTALL postgres;
LOAD postgres;
-- The shop's database: $LECTURE11_DSN if it's set (as for setup.sh), otherwise the default.
ATTACH coalesce(nullif(getenv('LECTURE11_DSN'), ''),
                'postgresql://postgres:postgres@localhost:5432/lecture11')
    AS shop (TYPE postgres, READ_ONLY);          -- the shop's live database
ATTACH 'files/warehouse.duckdb' AS warehouse;   -- created if it doesn't exist
USE warehouse;

-- E + L: copy the tables as they are, plus when we copied
CREATE SCHEMA IF NOT EXISTS raw;
CREATE OR REPLACE TABLE raw.orders      AS SELECT *, now() AS loaded_at FROM shop.orders;
CREATE OR REPLACE TABLE raw.order_items AS SELECT *, now() AS loaded_at FROM shop.order_items;
CREATE OR REPLACE TABLE raw.products    AS SELECT *, now() AS loaded_at FROM shop.products;
CREATE OR REPLACE TABLE raw.customers   AS SELECT *, now() AS loaded_at FROM shop.customers;

SELECT table_name, estimated_size AS rows
FROM duckdb_tables() WHERE database_name = 'warehouse' AND schema_name = 'raw'
ORDER BY table_name;
--  table_name  | rows
--  customers   |   30
--  order_items |  965
--  orders      |  600
--  products    |   37

-- ---- 2.2 T: transform inside the warehouse, with SQL views ----
-- staging: one cleaned view per source table. Rename to one style, pick the
-- columns; no joins, no WHERE, no business rules (dbt's convention).
CREATE SCHEMA IF NOT EXISTS staging;
CREATE OR REPLACE VIEW staging.stg_orders AS
SELECT orderID AS order_id, customerID AS customer_id, orderDate AS order_date,
       channel, status, orderTotal AS order_total
FROM raw.orders;
CREATE OR REPLACE VIEW staging.stg_order_items AS
SELECT orderID AS order_id, productID AS product_id, quantity, lineTotal AS line_total
FROM raw.order_items;
CREATE OR REPLACE VIEW staging.stg_products AS
SELECT productID AS product_id, productName AS product_name, category
FROM raw.products;
CREATE OR REPLACE VIEW staging.stg_customers AS
SELECT customerID AS customer_id, city
FROM raw.customers;

-- marts: the joins and the business rules, and what a dashboard reads.
-- fct_sales = one row per sold line; "completed only" is the definition of a sale, written once.
CREATE SCHEMA IF NOT EXISTS marts;
CREATE OR REPLACE VIEW marts.fct_sales AS
SELECT o.order_id, o.order_date, o.channel, c.city, p.category, p.product_name,
       i.quantity, i.line_total
FROM staging.stg_orders o
JOIN staging.stg_order_items i USING (order_id)
JOIN staging.stg_products    p USING (product_id)
JOIN staging.stg_customers   c USING (customer_id)
WHERE o.status = 'completed';
CREATE OR REPLACE VIEW marts.revenue_by_category AS
SELECT category, count(DISTINCT order_id) AS orders, sum(line_total) AS revenue
FROM marts.fct_sales
GROUP BY category;

SELECT sum(line_total) AS revenue FROM marts.fct_sales;
--  revenue
--  157078.41      <- the same number as in PostgreSQL: the copy is complete
SELECT * FROM marts.revenue_by_category ORDER BY revenue DESC LIMIT 5;
--  category | orders | revenue
--  Laptops  |     46 | 53412.00
--  Phones   |     38 | 25991.90
--  Audio    |     70 | 19038.90
--  Tablets  |     25 | 11753.30
--  Monitors |     32 | 11718.20

-- ---- 2.3 The warehouse is a copy: as of loaded_at ----
SELECT min(loaded_at) AS loaded_at, count(*) AS orders FROM raw.orders;
--           loaded_at            | orders
--  2026-12-10 22:51:22.954066+04 |    600      <- your time, of course
-- A change made in the shop after this moment is NOT in the warehouse until the
-- next load runs. Like a materialized view before REFRESH (Lecture 10, 2.6).
-- The full demo (a return in the shop, an incremental load that misses it,
-- a full reload that fixes it, a MERGE that copies one row): warehouse-demo.sql.

DETACH shop;

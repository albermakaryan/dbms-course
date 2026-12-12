-- ============================================================
-- Lecture 10 — Part 2: Views — one definition of a number
-- psql, connected to lecture10. Run it in order (2.6 changes data and
-- puts it back). Outputs: PostgreSQL 14 (the same on 16 and 18).
-- ============================================================

-- ---- 2.1 Three analysts, three "revenue 2024" numbers ----
-- Analyst 1 sums every order:
SELECT sum(orderTotal) AS revenue FROM orders;
--  177770.91         <- includes returned and cancelled orders
-- Analyst 2 keeps completed orders only:
SELECT sum(orderTotal) AS revenue FROM orders WHERE status = 'completed';
--  157078.41
-- Analyst 3 also wanted the salesperson, so joined employees:
SELECT sum(o.orderTotal) AS revenue
FROM orders o JOIN employees e USING (employeeID)
WHERE o.status = 'completed';
--  100222.48         <- the INNER JOIN dropped every online order (Lecture 4)
-- All three queries run without an error. Which one goes to the manager?

-- ---- 2.2 Write the definition once: CREATE VIEW ----
CREATE VIEW sales AS
SELECT o.orderID,
       o.orderDate,
       date_trunc('month', o.orderDate)::date AS month,
       o.channel,
       c.city,
       c.firstName || ' ' || c.lastName       AS customer,
       o.orderTotal
FROM orders o
JOIN customers c USING (customerID)
WHERE o.status = 'completed';
-- CREATE VIEW

-- Now everyone asks the view, like a table:
SELECT count(*) AS orders, sum(orderTotal) AS revenue FROM sales;
--  orders |  revenue
--     529 | 157078.41
SELECT city, count(*) AS orders, sum(orderTotal) AS revenue
FROM sales GROUP BY city ORDER BY revenue DESC;
--    city   | orders | revenue
--  Yerevan  |    280 | 88219.08
--  Gyumri   |    181 | 46999.14
--  Abovyan  |     29 | 12272.54
--  Vanadzor |     39 |  9587.65

-- ---- 2.3 Views on views: raw -> clean -> report ----
-- orders (raw table) -> sales (clean: completed, with city) -> monthly_revenue (report)
CREATE VIEW monthly_revenue AS
SELECT month, count(*) AS orders, sum(orderTotal) AS revenue
FROM sales
GROUP BY month;

SELECT * FROM monthly_revenue ORDER BY month DESC LIMIT 3;
--    month    | orders | revenue
--  2024-12-01 |     74 | 27875.83
--  2024-11-01 |     66 | 15381.65
--  2024-10-01 |     37 | 10956.11

-- ---- 2.4 Read the error: a view protects what it depends on ----
DROP VIEW sales;
-- ERROR:  cannot drop view sales because other objects depend on it
-- DETAIL:  view monthly_revenue depends on view sales
-- HINT:  Use DROP ... CASCADE to drop the dependent objects too.
ALTER TABLE orders DROP COLUMN channel;
-- ERROR:  cannot drop column channel of table orders because other objects depend on it
-- DETAIL:  view sales depends on column channel of table orders
-- view monthly_revenue depends on view sales
-- Good: nobody can break your report by accident.

-- The HINT's way: CASCADE drops the view AND everything built on it.
-- Inside a transaction, so we can look and then undo it:
BEGIN;
DROP VIEW sales CASCADE;
-- NOTICE:  drop cascades to view monthly_revenue
-- DROP VIEW
SELECT table_name FROM information_schema.views WHERE table_schema = 'public' ORDER BY table_name;
--  table_name
-- ------------
-- (0 rows)                      <- monthly_revenue is gone too
ROLLBACK;
SELECT table_name FROM information_schema.views WHERE table_schema = 'public' ORDER BY table_name;
--    table_name
--  monthly_revenue
--  sales                        <- both back
-- The same for the column: ALTER TABLE orders DROP COLUMN channel CASCADE;
-- NOTICE:  drop cascades to 2 other objects
-- DETAIL:  drop cascades to view sales
-- drop cascades to view monthly_revenue
-- CASCADE is never the quick fix: read the DETAIL first.

-- ---- 2.5 Trap: SELECT * in a view is frozen ----
BEGIN;
CREATE VIEW product_list AS SELECT * FROM products;
ALTER TABLE products ADD COLUMN warrantyMonths INT DEFAULT 24;
SELECT * FROM products     WHERE productID = 1;
--  productid |    productname     | ... | isactive | warrantymonths
--          1 | ThinkPad X1 Carbon | ... | t        |             24
SELECT * FROM product_list WHERE productID = 1;
--  productid |    productname     | ... | isactive
--          1 | ThinkPad X1 Carbon | ... | t              <- no warrantyMonths
ROLLBACK;   -- in PostgreSQL even CREATE and ALTER can be rolled back
-- The * was replaced by the column list when the view was created.
-- Name the columns in a view; then nobody expects otherwise.

-- ---- 2.6 Materialized view: fast, but a snapshot ----
-- A materialized view runs the query once and STORES the result.
CREATE MATERIALIZED VIEW monthly_revenue_saved AS
SELECT * FROM monthly_revenue;
-- SELECT 12

-- Who stores rows on disk? (pg_relation_size = the space a relation's rows take)
SELECT relname AS name,
       CASE relkind WHEN 'r' THEN 'table' WHEN 'v' THEN 'view' WHEN 'm' THEN 'materialized view' END AS kind,
       pg_relation_size(oid) AS bytes_on_disk
FROM pg_class
WHERE relname IN ('orders', 'sales', 'monthly_revenue', 'monthly_revenue_saved')
ORDER BY bytes_on_disk DESC, name;
--          name          |       kind        | bytes_on_disk
--  orders                | table             |         65536
--  monthly_revenue_saved | materialized view |          8192    <- 12 rows, one 8 kB page
--  monthly_revenue       | view              |             0    <- only the query is stored
--  sales                 | view              |             0

-- A new December sale arrives (committed this time):
INSERT INTO orders VALUES (1601, 3, NULL, '2024-12-31', '20:00', 'online', 'card', 'completed', NULL, NULL, 1100.00);
SELECT 'view' AS source, revenue FROM monthly_revenue WHERE month = '2024-12-01'
UNION ALL
SELECT 'materialized', revenue FROM monthly_revenue_saved WHERE month = '2024-12-01';
--     source    | revenue
--  view         | 28975.83
--  materialized | 27875.83     <- yesterday's number, no warning

REFRESH MATERIALIZED VIEW monthly_revenue_saved;
SELECT 'view' AS source, revenue FROM monthly_revenue WHERE month = '2024-12-01'
UNION ALL
SELECT 'materialized', revenue FROM monthly_revenue_saved WHERE month = '2024-12-01';
--     source    | revenue
--  view         | 28975.83
--  materialized | 28975.83

-- Put the data back:
DELETE FROM orders WHERE orderID = 1601;
REFRESH MATERIALIZED VIEW monthly_revenue_saved;

-- ---- 2.7 Analysts get views, not tables ----
-- A role = a user (or group) of the database. (Roles belong to the whole
-- server, so this one is dropped again at the end.)
CREATE ROLE course_analyst;
GRANT SELECT ON sales, monthly_revenue TO course_analyst;
SET ROLE course_analyst;                 -- act as that user for a moment
SELECT count(*) FROM sales;
--  529
SELECT count(*) FROM orders;
-- ERROR:  permission denied for table orders
-- The view works even though its tables are off limits: the view runs
-- with the rights of its owner.
RESET ROLE;
DROP OWNED BY course_analyst;
DROP ROLE course_analyst;

-- ============================================================
-- Lecture 11 — Part 5: Data tests (what dbt calls "tests")
-- DuckDB. Run from the lecture_11/ folder, after Part 3.
-- A test is a query that returns the BAD rows (or, for a reconciliation, the difference).
-- 0 rows, or a difference of 0, = pass.
-- The same four tests, on the lake (with the double load) and on the lakehouse.
-- ============================================================

INSTALL postgres;  LOAD postgres;
INSTALL ducklake;  LOAD ducklake;
-- The shop's database: $LECTURE11_DSN if it's set (as for setup.sh), otherwise the default.
ATTACH coalesce(nullif(getenv('LECTURE11_DSN'), ''),
                'postgresql://postgres:postgres@localhost:5432/lecture11')
    AS shop (TYPE postgres, READ_ONLY);
ATTACH 'ducklake:files/lakehouse.ducklake' AS lakehouse (DATA_PATH 'files/lakehouse/');

CREATE OR REPLACE TEMP VIEW lake_orders AS
SELECT * FROM read_parquet('files/lake/*/*.parquet', hive_partitioning = true);

-- ---- 5.1 Each test on its own ----
-- unique: every orderID once
SELECT orderID, count(*) AS copies
FROM lake_orders GROUP BY orderID HAVING count(*) > 1
ORDER BY orderID LIMIT 3;
--  orderid | copies
--     1515 |      2
--     1516 |      2
--     1517 |      2
-- (86 orderIDs in all: every December order, from the double load in Part 3)

-- ---- 5.2 All tests, both places, one table ----
WITH checks AS (
    SELECT 'lake' AS place, * FROM lake_orders
    UNION ALL BY NAME
    SELECT 'lakehouse' AS place, * FROM lakehouse.orders
)
SELECT place,
       count(*) - count(DISTINCT orderID)                                   AS unique_orderID,
       count(*) FILTER (WHERE customerID IS NULL)                           AS not_null_customerID,
       count(*) FILTER (WHERE status NOT IN ('completed', 'returned', 'cancelled')) AS accepted_status,
       sum(orderTotal) FILTER (WHERE status = 'completed')
         - (SELECT sum(orderTotal) FROM shop.orders WHERE status = 'completed') AS revenue_vs_source
FROM checks
GROUP BY place
ORDER BY place;
--    place   | unique_orderID | not_null_customerID | accepted_status | revenue_vs_source
--  lake      |             86 |                   0 |               0 |          27875.83
--  lakehouse |              0 |                   0 |               0 |              0.00
-- Every column should be 0. The lake fails two tests; the lakehouse passes all four.
-- In dbt you'd write these as `unique`, `not_null`, `accepted_values` in a YAML file,
-- and the load stops before a dashboard ever sees the numbers.

DETACH lakehouse;
DETACH shop;

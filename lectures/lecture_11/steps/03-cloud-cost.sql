-- ============================================================
-- Lecture 11 — Part 4: In the cloud, you pay for what a query reads
-- DuckDB. Run from the lecture_11/ folder, after Part 3 (it reads files/lake/).
-- ============================================================

-- ---- 4.1 How many bytes does each column take? ----
-- parquet_metadata reads only the footer of each file (Lecture 8, Part 1.2).
-- (Column names are lower case: PostgreSQL stored them that way.)
SELECT path_in_schema AS column_name,
       sum(total_compressed_size) AS bytes
FROM parquet_metadata('files/lake/*/data_0.parquet')
GROUP BY column_name
ORDER BY bytes DESC;
--   column_name  | bytes
--  ordertime     |  4520
--  ordertotal    |  3290
--  orderid       |  2753
--  customerid    |  1918
--  orderdate     |  1739
--  employeeid    |  1244
--  deliverydate  |  1138
--  status        |  1110
--  paymentmethod |  1034
--  rating        |  1004
--  channel       |   903

-- ---- 4.2 What would two queries read? ----
-- SELECT * reads every column. The monthly report needs only status and orderTotal
-- (the month is in the folder name, so it costs nothing).
SELECT sum(total_compressed_size) AS select_star_bytes,
       sum(total_compressed_size) FILTER (WHERE path_in_schema IN ('status', 'ordertotal')) AS report_bytes,
       round(100.0 * report_bytes / select_star_bytes, 1) AS report_pct
FROM parquet_metadata('files/lake/*/data_0.parquet');
--  select_star_bytes | report_bytes | report_pct
--              20653 |         4400 |       21.3
-- (The byte counts can differ by a few bytes from run to run; the 21.3% doesn't.)
-- Our lake is 20 kB, so it costs nothing. A company table of 10 TB isn't: the report
-- would be billed for about a fifth of what SELECT * is billed for. Same answer.

-- ---- 4.3 LIMIT doesn't make it cheaper ----
-- In DuckDB LIMIT 10 stops early. BigQuery bills the columns of the whole table:
-- "Applying a LIMIT clause to a SELECT * query does not affect the amount of data read."
SELECT * FROM read_parquet('files/lake/*/data_0.parquet') LIMIT 3;
--  (3 rows, all 11 columns + order_month)

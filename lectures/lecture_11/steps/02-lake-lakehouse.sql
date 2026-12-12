-- ============================================================
-- Lecture 11 — Part 3: Data lake, then lakehouse
-- DuckDB. Run from the lecture_11/ folder:   duckdb
--   then   .read steps/02-lake-lakehouse.sql
-- Start without files/lake/, files/lakehouse/ and files/lakehouse.ducklake (delete them
-- if they're there), so the version numbers below match.
-- ============================================================

INSTALL postgres;
LOAD postgres;
-- The shop's database: $LECTURE11_DSN if it's set (as for setup.sh), otherwise the default.
ATTACH coalesce(nullif(getenv('LECTURE11_DSN'), ''),
                'postgresql://postgres:postgres@localhost:5432/lecture11')
    AS shop (TYPE postgres, READ_ONLY);

-- ---- 3.1 The lake: just files, one folder per month ----
-- The folder name carries the year too (2024-12, not 12): next December gets its own folder.
COPY (SELECT *, strftime(orderDate, '%Y-%m') AS order_month FROM shop.orders)
TO 'files/lake' (FORMAT parquet, PARTITION_BY (order_month));

SELECT file FROM glob('files/lake/*/*.parquet') ORDER BY file LIMIT 3;
--  files/lake/order_month=2024-01/data_0.parquet
--  files/lake/order_month=2024-02/data_0.parquet
--  files/lake/order_month=2024-03/data_0.parquet
-- (12 folders, one Parquet file in each)

SELECT count(*) AS orders, sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
FROM read_parquet('files/lake/*/*.parquet', hive_partitioning = true);

--  orders | completed_revenue
--     600 |         157078.41

-- ---- 3.2 Trap: a load that ran twice ----
-- The December load timed out, so a colleague ran it again. Both files are now there.
COPY (SELECT * FROM shop.orders WHERE strftime(orderDate, '%Y-%m') = '2024-12')
TO 'files/lake/order_month=2024-12/data_retry.parquet' (FORMAT parquet);

SELECT count(*) AS orders, sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
FROM read_parquet('files/lake/*/*.parquet', hive_partitioning = true);
-- orders | completed_revenue
--    686 |         184954.24
-- December (86 orders, 27,875.83) is counted twice. No error, no warning:
-- a folder of files has no idea what a "load" is.

-- What's in the folder now:
SELECT regexp_extract(filename, 'lake/(.*)', 1) AS file, count(*) AS orders
FROM read_parquet('files/lake/*/*.parquet', filename = true, hive_partitioning = true)
GROUP BY filename, order_month ORDER BY order_month, file;
--  order_month=2024-01/data_0.parquet      40      (… one file per month …)
--  order_month=2024-11/data_0.parquet      73
--  order_month=2024-12/data_0.parquet      86
--  order_month=2024-12/data_retry.parquet  86      <- the retry
-- To be fair to the lake: a careful job would overwrite December's folder instead of
-- adding a file. But while it rewrites, readers see December half-written or missing,
-- and if it fails half-way December stays broken. The lake lacks a COMMIT, not care.

-- The folder name is a column: a filter on it skips the other folders.
EXPLAIN ANALYZE
SELECT count(*) FROM read_parquet('files/lake/*/*.parquet', hive_partitioning = true)
WHERE order_month = '2024-12';
-- In the plan, under Table Scan:
--  File Filters: order_month = '2024-12'
--  Scanning Files: 2/13          <- only December's folder is read (both files in it)
--  Total Files Read: 2

-- ---- 3.3 The lakehouse: the same Parquet files, plus a catalog ----
INSTALL ducklake;
LOAD ducklake;
ATTACH 'ducklake:files/lakehouse.ducklake' AS lakehouse
    (DATA_PATH 'files/lakehouse/', DATA_INLINING_ROW_LIMIT 0);
    -- DATA_INLINING_ROW_LIMIT 0: always write Parquet files, even for a few rows

CREATE TABLE lakehouse.orders AS SELECT * FROM shop.orders;

SELECT file FROM glob('files/lakehouse/**/*.parquet');
--  files/lakehouse/main/orders/ducklake-01a2614c-50f8-7e47-9f37-aca45ad469b4.parquet
-- Still a Parquet file. What's new is the catalog (files/lakehouse.ducklake):
-- a small database that records which files make up the table right now.

SELECT count(*) AS orders, sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
FROM lakehouse.orders;
-- orders | completed_revenue
--    600 |         157078.41

-- Reload December as ONE transaction
BEGIN;
DELETE FROM lakehouse.orders WHERE month(orderDate) = 12;
INSERT INTO lakehouse.orders SELECT * FROM shop.orders WHERE month(orderDate) = 12;
COMMIT;

SELECT count(*) AS orders, sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
FROM lakehouse.orders;
-- orders | completed_revenue
--    600 |         157078.41      <- reloaded, not doubled

-- A reload that fails half-way:
BEGIN;
DELETE FROM lakehouse.orders WHERE month(orderDate) = 12;
SELECT count(*) AS orders FROM lakehouse.orders;
--  514          <- inside this transaction, December is gone.
-- Any OTHER connection still sees 600 / 157,078.41 at this moment: readers never see a
-- half-finished load (the notebook shows it with a second connection, duck_reader).
INSERT INTO lakehouse.orders SELECT * REPLACE ('n/a' AS orderTotal) FROM shop.orders WHERE month(orderDate) = 12;
-- Conversion Error: Could not convert string "n/a" to DECIMAL(10,2)
ROLLBACK;

SELECT count(*) AS orders, sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
FROM lakehouse.orders;
-- orders | completed_revenue
--    600 |         157078.41      <- December's DELETE was undone too

-- ---- 3.4 Time travel: every commit is a version ----
SET VARIABLE before_mistake = now();                       -- note the time
DELETE FROM lakehouse.orders WHERE status = 'completed';   -- oops, committed

SELECT snapshot_id, changes FROM lakehouse.snapshots() ORDER BY snapshot_id;
--  snapshot_id | changes
--            0 | {schemas_created=[main]}
--            1 | {tables_created=[main.orders], tables_inserted_into=[1]}
--            2 | {tables_inserted_into=[1], tables_deleted_from=[1]}      <- the December reload
--            3 | {tables_deleted_from=[1]}                                <- the oops
-- The rolled-back reload left no version at all.

SELECT count(*) AS orders FROM lakehouse.orders;
--  71          <- only returned and cancelled orders left
-- Read the table as it was: by time (how analysts ask), or by version number.
SELECT count(*) AS orders, sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
FROM lakehouse.orders AT (TIMESTAMP => getvariable('before_mistake'));
-- orders | completed_revenue
--    600 |         157078.41      <- the table as it was before the mistake
SELECT count(*) AS orders, sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
FROM lakehouse.orders AT (VERSION => 2);
-- orders | completed_revenue
--    600 |         157078.41      <- the same moment: version 2

-- Undo the mistake: copy the deleted rows back from version 2.
INSERT INTO lakehouse.orders
SELECT * FROM lakehouse.orders AT (VERSION => 2) WHERE status = 'completed';
SELECT count(*) AS orders, sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
FROM lakehouse.orders;
-- orders | completed_revenue
--    600 |         157078.41

-- How does it work? The catalog lists the table's Parquet files. Files are never changed:
-- a DELETE writes a small delete file that lists the rows gone from a data file.
-- The table now = each current file's rows minus its deleted rows.
SELECT f.data_file_id, f.record_count AS rows_in_file,
       coalesce(d.delete_count, 0) AS rows_deleted,
       f.record_count - coalesce(d.delete_count, 0) AS rows_in_table
FROM __ducklake_metadata_lakehouse.ducklake_data_file f
LEFT JOIN __ducklake_metadata_lakehouse.ducklake_delete_file d
       ON d.data_file_id = f.data_file_id AND d.end_snapshot IS NULL
WHERE f.end_snapshot IS NULL               -- files that are part of the table now
ORDER BY f.data_file_id;
--  data_file_id | rows_in_file | rows_deleted | rows_in_table
--             0 |          600 |          541 |            59   <- file A, the load: December and completed deleted
--             1 |           86 |           74 |            12   <- file B, December reloaded: completed deleted
--             5 |          529 |            0 |           529   <- file C, the restore
--                                              total:   600

DETACH lakehouse;
DETACH shop;

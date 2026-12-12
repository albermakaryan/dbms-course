# Lecture 11, Part 3 in detail: data lake, then lakehouse

*A reading companion to Part 3 of `lecture-11-notebook.py` and `steps/02-lake-lakehouse.sql`. Every number below comes from a real run (PostgreSQL 18, DuckDB 2.0.1 with its `ducklake` extension); sources are at the end.*

**In one sentence:** a data lake is cheap folders of files that any engine can read, but it has no transactions, so a load that ran twice silently doubles a number; a lakehouse keeps the same files and adds a **catalog** that gives them back `COMMIT`, `ROLLBACK` and versions.

---

## Three places to keep data for analysis

| | warehouse (Part 2) | data lake | lakehouse |
|---|---|---|---|
| what it is | tables inside one database system | folders of files (Parquet, CSV, JSON…) | the lake's files **plus a catalog** |
| who can read it | that system's SQL | any engine that reads the files | any engine that understands the table format |
| transactions | yes | **no** | yes |
| versions / time travel | depends on the product | no | yes |
| a load that ran twice | caught by keys or transactions | **counted twice, no error** (unless the job overwrites carefully) | a reload in one transaction replaces, not doubles |
| a reader during a reload | sees the old data | **sees the half-written folder** | sees the old data until `COMMIT` |
| examples | Snowflake, BigQuery, Redshift, Databricks; here DuckDB | cloud storage full of Parquet; here `files/lake/` | Apache Iceberg, Delta Lake; here DuckLake |

(Notebook diagram *Warehouse, lake, lakehouse*. The tool names are examples, not a recommendation.)

## Words for this part

| word | meaning |
|---|---|
| **data lake** | data kept as files, "in its natural, raw format"[^lake] |
| **Parquet** | a column-based file format that stores each column's type (Lecture 8) |
| **Hive partitioning** | one folder per value, named `key=value` (`order_month=2024-12/`); the folder name becomes a column (Lecture 8) |
| **pruning** | skipping the files a filter can't need |
| **lakehouse** | a lake whose files are managed as tables, with transactions and versions |
| **table format** | the rules and the catalog that turn files into a table: Apache Iceberg, Delta Lake, DuckLake |
| **catalog** | a small database that records which files make up each table, version by version |
| **snapshot / version** | the state of the table after one commit |
| **time travel** | reading the table as it was at an older time or version |
| **delete file** | a small file that lists the deleted rows of a data file, so the data file itself never changes |

---

## The data lake

A data lake is "a system or repository of data stored in its natural, raw format, usually object blobs or files".[^lake] In practice: cheap cloud storage full of Parquet files. The Lakehouse paper describes lakes as "low-cost storage systems with a file API that hold data in generic and usually open file formats", which "punted the problem of data quality and governance downstream".[^lakehouse] Or, less politely: "Poorly managed data lakes have been facetiously called data swamps."[^lake]

The numbers 3.1–3.4 are the notebook's subsections. Run the demo in the notebook (Part 3) or in the DuckDB command line from `lecture_11/`: `duckdb`, then `.read steps/02-lake-lakehouse.sql`. Start without `files/lake/`, `files/lakehouse/` and `files/lakehouse.ducklake` (the notebook empties `files/` itself), so the version numbers match.

### 3.1 The lake: one folder per month

```sql
COPY (SELECT *, strftime(orderDate, '%Y-%m') AS order_month FROM shop.orders)
TO 'files/lake' (FORMAT parquet, PARTITION_BY (order_month));
```

DuckDB writes one folder per month, each with one Parquet file:

```text
files/lake/order_month=2024-01/data_0.parquet
files/lake/order_month=2024-02/data_0.parquet
files/lake/order_month=2024-03/data_0.parquet
…
```

The folder name carries the **year** too. `month(orderDate)` alone (`order_month=12/`) works for one year of data and breaks the next: December 2025 would land in the same folder as December 2024.

Read the whole lake as one table with a glob (`*` = any folder, any file):

```sql
SELECT count(*) AS orders, sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
FROM read_parquet('files/lake/*/*.parquet', hive_partitioning = true);
```

| orders | completed_revenue |
|---|---|
| 600 | 157,078.41 |

Complete: the same numbers as the shop's database.

### 3.2 The trap: a load that ran twice

The December load timed out, so a colleague ran it again. The first file was already written, so now there are two:

```sql
COPY (SELECT * FROM shop.orders WHERE strftime(orderDate, '%Y-%m') = '2024-12')
TO 'files/lake/order_month=2024-12/data_retry.parquet' (FORMAT parquet);
```

The same query as before:

| orders | completed_revenue |
|---|---|
| **686** | **184,954.24** |

December (86 orders, 27,875.83 completed revenue) is counted twice. **No error, no warning.** A folder of files has no idea what a "load" is: reading `*.parquet` reads every file that is there.

What the folder holds now (`filename = true` adds each row's file name):

```sql
SELECT regexp_extract(filename, 'lake/(.*)', 1) AS file, count(*) AS orders
FROM read_parquet('files/lake/*/*.parquet', filename = true, hive_partitioning = true)
GROUP BY filename, order_month ORDER BY order_month, file;
```

```text
order_month=2024-01/data_0.parquet        40
order_month=2024-02/data_0.parquet        33
…
order_month=2024-11/data_0.parquet        73
order_month=2024-12/data_0.parquet        86
order_month=2024-12/data_retry.parquet    86     <- the retry
```

13 files: twelve months plus the retry.

**To be fair to the lake:** a careful job **overwrites** December's folder instead of adding a file, and the duplicate is gone. What it can't avoid: while it rewrites, anyone reading sees December half-written or missing; and if the job fails half-way, December stays broken until someone notices. The lake lacks a `COMMIT`, not care.

#### What the folder names buy you: pruning (step file only)

In Hive partitioning, "the partition key has a value that is determined by the name of the folder", and "Filters on the partition keys are automatically pushed down into the files. This way the system skips reading files that are not necessary to answer a query."[^hive]

```sql
EXPLAIN ANALYZE
SELECT count(*) FROM read_parquet('files/lake/*/*.parquet', hive_partitioning = true)
WHERE order_month = '2024-12';
```

The plan's `Table Scan` box, in full (paths shortened):

```text
Function: READ_PARQUET
File Filters: order_month = '2024-12'
Scanning Files: 2/13
Total Files Read: 2
Filename(s): files/lake/order_month=2024-12/data_0.parquet, files/lake/order_month=2024-12/data_retry.parquet
Row Groups Scanned: 2 / 2
172 rows
```

Only December's folder is read: cheap and fast. But notice the **2**: both December files are read, because nothing tells the engine that one of them is a retry. (Notebook diagram *The folder name is the column*.)

---

## The lakehouse

The Lakehouse paper defines it as a system "characterized by (i) open direct-access data formats, such as Apache Parquet and ORC, (ii) first-class support for machine learning and data science workloads, and (iii) state-of-the-art performance".[^lakehouse] For an analyst the point is simpler: keep the lake's cheap, open files, and add back what databases always had: **transactions and versions**.

The trick is a **table format**: a catalog that records which files make up the table right now. At work it is almost always one of two:

- **Apache Iceberg**, "a high-performance format for huge analytic tables".[^iceberg] Thoughtworks' Technology Radar (April 2026) puts it in *Adopt*, as "a default choice for organizations building modern data platforms", supported "including AWS (Athena, EMR, Redshift), Snowflake, Databricks and Google BigQuery".[^radar]
- **Delta Lake**, Databricks' format: "an open source project that enables building a Lakehouse architecture on top of data lakes".[^delta] (Databricks added Iceberg v3 support as a public preview in 2026.[^futurum])

This lecture uses **DuckLake** ("a lightweight one-stop solution if you need a lakehouse, i.e., a data lake with a catalog"[^ducklake]; version 1.0 in April 2026[^ducklake10]) because it runs on a laptop and is easy to look inside. The idea is the same: **at work, this is Iceberg, or Delta Lake on Databricks.** (Notebook diagram *A folder of files, or a table*.)

### 3.3 The lakehouse: the same files, plus a catalog

#### Create a lakehouse table

```sql
INSTALL ducklake;
LOAD ducklake;
ATTACH 'ducklake:files/lakehouse.ducklake' AS lakehouse
    (DATA_PATH 'files/lakehouse/', DATA_INLINING_ROW_LIMIT 0);

CREATE TABLE lakehouse.orders AS SELECT * FROM shop.orders;
```

- `files/lakehouse.ducklake` is the **catalog**; `files/lakehouse/` holds the **data files**.
- `DATA_INLINING_ROW_LIMIT 0`: by default DuckLake keeps very small changes (up to 10 rows) inside the catalog instead of writing a file[^inlining]; `0` makes it always write Parquet, so you can see the files.

The data is still an ordinary Parquet file:

```text
files/lakehouse/main/orders/ducklake-01a2614c-….parquet
```

and the table has 600 orders, 157,078.41. So far nothing is new. The difference shows when something goes wrong.

#### Reload December as one transaction

```sql
BEGIN;
DELETE FROM lakehouse.orders WHERE month(orderDate) = 12;
INSERT INTO lakehouse.orders SELECT * FROM shop.orders WHERE month(orderDate) = 12;
COMMIT;
```

Still **600 orders, 157,078.41**: reloaded, not doubled. Readers see either the old December or the new one, never both and never none.

#### A reload that fails half-way

December is deleted, and then the new data turns out to be broken. Half-way, before the failing `INSERT`, the notebook counts the table twice: from the loading job's own connection, and from a **second connection** (`duck_reader`) playing a dashboard:

| who reads, half-way | orders | completed_revenue |
|---|---|---|
| the loading job (inside its transaction) | 514 | 129,202.58 |
| a dashboard (another connection), at the same moment | **600** | **157,078.41** |

**Readers never see a half-finished load.** This is the main thing a lakehouse gives back: the isolation of Lecture 10's 1.3, now on files. (In a lake, the dashboard would have counted whatever files were in the folder at that moment.)

Then the load itself fails:

```sql
INSERT INTO lakehouse.orders
SELECT * REPLACE ('n/a' AS orderTotal) FROM shop.orders WHERE month(orderDate) = 12;
-- Conversion Error: Could not convert string "n/a" to DECIMAL(10,2)
ROLLBACK;
```

(`REPLACE ('n/a' AS orderTotal)` imitates a broken file: the text `n/a` where a number should be.) After `ROLLBACK`: **600 orders, 157,078.41**. December's `DELETE` was undone too. In the lake, the same accident would have left December missing or doubled, depending on when it failed.

> **The lake had to re-invent `COMMIT`.** That is what "lakehouse" means. (Lecture 10's all-or-nothing, for files.)

### 3.4 Time travel: every commit is a version

Now a real mistake, committed: someone deletes all completed orders. Just before, note the time:

```sql
SET VARIABLE before_mistake = now();                       -- note the time
DELETE FROM lakehouse.orders WHERE status = 'completed';   -- oops, committed
SELECT count(*) AS orders FROM lakehouse.orders;           -- 71: only returned and cancelled are left
```

Every commit made a version:

```sql
SELECT snapshot_id, changes FROM lakehouse.snapshots() ORDER BY snapshot_id;
```

| snapshot_id | changes | what it was |
|---|---|---|
| 0 | schemas_created: main | the empty lakehouse |
| 1 | tables_created, tables_inserted_into | the first load |
| 2 | tables_inserted_into, tables_deleted_from | the December reload |
| 3 | tables_deleted_from | the oops |

The failed reload of 3.3 left **no version at all**: it was rolled back. Read the table as it was before the mistake, by **time** or by **version**:[^timetravel]

```sql
SELECT count(*) AS orders, sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
FROM lakehouse.orders AT (TIMESTAMP => getvariable('before_mistake'));

SELECT count(*) AS orders, sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
FROM lakehouse.orders AT (VERSION => 2);
```

| read as | orders | completed_revenue |
|---|---|---|
| `AT (TIMESTAMP => before_mistake)` | 600 | 157,078.41 |
| `AT (VERSION => 2)` | 600 | 157,078.41 |

Both name the same moment. Analysts usually ask by time ("as of this morning, 9:00"), and so do the big platforms: Snowflake `AT(TIMESTAMP => …)`,[^sftt] BigQuery `FOR SYSTEM_TIME AS OF …`,[^bqtt] Iceberg in Spark `TIMESTAMP AS OF …`.[^icett] (`SET VARIABLE` keeps a value for the session; `getvariable` reads it.[^setvar])

And undo the mistake by copying the deleted rows back from version 2:

```sql
INSERT INTO lakehouse.orders
SELECT * FROM lakehouse.orders AT (VERSION => 2) WHERE status = 'completed';
```

600 orders, 157,078.41 again (this restore is version 4). Compare Q&A 4: in PostgreSQL there is no undo after `COMMIT`; here an old version is still readable. (Notebook diagram *Every commit is a version*.)

#### How it works: a version is a list of files (step file only)

The catalog is a small database of its own. Its `ducklake_data_file` table lists the table's Parquet files; `ducklake_delete_file` lists, per data file, how many of its rows have been deleted. The table now is each current file's rows **minus** its deleted rows:

```sql
SELECT f.data_file_id, f.record_count AS rows_in_file,
       coalesce(d.delete_count, 0) AS rows_deleted,
       f.record_count - coalesce(d.delete_count, 0) AS rows_in_table
FROM __ducklake_metadata_lakehouse.ducklake_data_file f
LEFT JOIN __ducklake_metadata_lakehouse.ducklake_delete_file d
       ON d.data_file_id = f.data_file_id AND d.end_snapshot IS NULL
WHERE f.end_snapshot IS NULL               -- files that are part of the table now
ORDER BY f.data_file_id;
```

| file | rows in file | rows deleted | rows in the table |
|---|---|---|---|
| A (id 0): the load | 600 | 541 | 59 |
| B (id 1): December, reloaded | 86 | 74 | 12 |
| C (id 5): the restore | 529 | 0 | 529 |
| **total** | 1,215 | 615 | **600** |

The files hold 1,215 rows, but only 600 are in the table: the rest are hidden by delete files. (A's 541 = its 86 December rows + its 455 other completed rows; B's 74 = its completed December rows. 59 + 12 = the 71 returned and cancelled orders the oops left; C brings back the 529 completed ones.)

- A file "is part of the table starting with" its `begin_snapshot`; while `end_snapshot` is NULL, "the file is currently part of the table".[^ducklakefiles]
- **Files are never changed.** A `DELETE` writes a small **delete file** that holds "the positions of rows that are deleted within a data file".[^ducklakefiles]
- So: A is the first load (600 rows). The December reload deleted A's December rows (a delete file) and wrote B (86 new December rows). The oops deleted A's and B's completed rows (more delete files). The restore wrote C (529 completed rows).
- **Version 2 = A without its December rows + B.** Reading an old version just means using the old list of files and delete files. That is the whole trick behind time travel.

(Notebook diagram *A version is a list of files*.)

---

## What this means for you as an analyst

- **Reading a lake folder?** Ask how files get there. Check for duplicates before you sum: `count(*)` vs `count(DISTINCT orderID)` (Part 5 makes it a data test: the lake has 86 duplicate orders, the lakehouse 0).
- **Filter on the partition column** (`order_month`, a date folder): the engine skips the other folders (`Scanning Files: 2/13`). Filtering on a column *inside* the files doesn't skip folders.
- **Prefer the table over the folder.** If a lakehouse table exists (Iceberg, Delta Lake, DuckLake), read the table, not `*.parquet` underneath it: the files above hold 1,215 rows, the table 600. Only the catalog knows which rows are current.
- **Ask "as of when?" with a time.** `AT (TIMESTAMP => …)` / `FOR SYSTEM_TIME AS OF …` answers "what did the dashboard show last Monday?".
- **A mistake in a lakehouse is often recoverable**: read the version before it, and copy back. Ask before you assume the data is gone.

## Common traps

| trap | what happens | what helps |
|---|---|---|
| a load re-run into a lake folder | numbers doubled, no error (686 / 184,954.24) | load in one transaction (lakehouse), or a uniqueness test |
| a load that fails half-way in a lake | a month missing or doubled | a table format: the failed load is rolled back |
| reading the files under a lakehouse table directly | you read deleted and replaced rows too (1,215 instead of 600) | read through the catalog (the table) |
| partitioning by month only (`order_month=12`) | next year's December lands in the same folder | put the year in the folder: `order_month=2024-12` |
| a filter on a non-partition column | every file is opened | filter on the folder column too |

## Check yourself

1. The lake says 184,954.24, the shop 157,078.41. Where would you look first?
   *At the files: two files in `order_month=2024-12/`. The December load ran twice (86 orders, 27,875.83 counted again).*
2. Why does `Scanning Files: 2/13` read two files for one month?
   *Pruning uses the folder name; both December files are in December's folder. The engine can't tell a retry from new data.*
3. What does a lakehouse add to a lake, in one line?
   *A catalog that records which files make up the table, so changes can be committed, rolled back and versioned.*
4. After the failed reload, why does `snapshots()` show no version for it?
   *It was rolled back: a version exists only for a commit.*
5. Version 2 is made of which files?
   *File A without its December rows (a delete file hides them) plus file B, the reloaded December.*
6. A careful lake job overwrites December's folder instead of adding a file. What can still go wrong?
   *A reader during the rewrite sees December half-written or missing, and a failed rewrite leaves it broken. The lakehouse's reload is one transaction: readers see 600 the whole time (the second connection in 3.3).*

---

## Sources

[^lake]: Wikipedia, Data lake: "A data lake is a system or repository of data stored in its natural, raw format, usually object blobs or files."; "Poorly managed data lakes have been facetiously called data swamps." https://en.wikipedia.org/wiki/Data_lake
[^lakehouse]: M. Armbrust, A. Ghodsi, R. Xin, M. Zaharia, *Lakehouse: A New Generation of Open Platforms that Unify Data Warehousing and Advanced Analytics*, CIDR 2021: the Lakehouse is "characterized by (i) open direct-access data formats, such as Apache Parquet and ORC, (ii) first-class support for machine learning and data science workloads, and (iii) state-of-the-art performance"; data lakes are "low-cost storage systems with a file API that hold data in generic and usually open file formats" that "punted the problem of data quality and governance downstream". https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf
[^hive]: DuckDB documentation (2.0), Hive Partitioning: "Within each folder, the partition key has a value that is determined by the name of the folder."; Filter Pushdown: "Filters on the partition keys are automatically pushed down into the files. This way the system skips reading files that are not necessary to answer a query." https://duckdb.org/docs/2.0/data/partitioning/hive_partitioning.html
[^iceberg]: Apache Iceberg: "Iceberg is a high-performance format for huge analytic tables." https://iceberg.apache.org/
[^ducklake]: DuckLake documentation: "DuckLake provides a lightweight one-stop solution if you need a lakehouse, i.e., a data lake with a catalog." https://ducklake.select/docs/stable/
[^inlining]: DuckLake documentation, Data Inlining: "Data inlining is enabled by default with a row limit of 10."; "The DATA_INLINING_ROW_LIMIT parameter of the ATTACH statement overrides the default for the attached catalog." https://ducklake.select/docs/stable/duckdb/advanced_features/data_inlining
[^timetravel]: DuckLake documentation, Time Travel: `SELECT * FROM tbl AT (VERSION => 3);`; `SELECT * FROM tbl AT (TIMESTAMP => now() - INTERVAL '1 week');`; "The snapshot to query can be specified either (1) using a timestamp, or (2) explicitly using a snapshot identifier." https://ducklake.select/docs/stable/duckdb/usage/time_travel
[^setvar]: DuckDB documentation (2.0), SET VARIABLE: "The SET VARIABLE statement assigns a value to a variable, which can be accessed using the getvariable call"; "SQL-level variables are visible only in the current session and not persisted." https://duckdb.org/docs/2.0/sql/statements/set_variable.html
[^sftt]: Snowflake documentation, AT | BEFORE: `SELECT * FROM my_table AT(TIMESTAMP => 'Wed, 26 Jun 2024 09:20:00 -0700'::TIMESTAMP_LTZ);` https://docs.snowflake.com/en/sql-reference/constructs/at-before
[^bqtt]: Google Cloud, BigQuery, Access historical data: `FOR SYSTEM_TIME AS OF TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 1 HOUR);` https://docs.cloud.google.com/bigquery/docs/access-historical-data
[^icett]: Apache Iceberg documentation, Spark Queries, Time travel: `SELECT * FROM prod.db.table TIMESTAMP AS OF '1986-10-26 01:21:00';` https://iceberg.apache.org/docs/latest/spark-queries/
[^radar]: Thoughtworks Technology Radar, Apache Iceberg (Adopt, April 2026): "we recommend it as a default choice for organizations building modern data platforms"; "including AWS (Athena, EMR, Redshift), Snowflake, Databricks and Google BigQuery". https://www.thoughtworks.com/en-cl/radar/languages-and-frameworks/apache-iceberg
[^delta]: Delta Lake documentation: "Delta Lake is an open source project that enables building a Lakehouse architecture on top of data lakes." https://docs.delta.io/latest/index.html
[^futurum]: Futurum, *Can Databricks Out-Iceberg the Competition?* (20 April 2026): "Databricks has launched the public preview of Apache Iceberg v3 support". https://futurumgroup.com/insights/can-databricks-out-iceberg-the-competition/
[^ducklake10]: DuckLake blog, 13 April 2026: "We are happy to release DuckLake 1.0, a production-ready lakehouse format specification built on SQL." https://ducklake.select/2026/04/13/ducklake-10/
[^ducklakefiles]: DuckLake specification, ducklake_data_file: "The file is part of the table starting with this snapshot id."; "If end_snapshot is NULL, the file is currently part of the table."; ducklake_delete_file: "Delete files contain the positions of rows that are deleted within a data file." https://ducklake.select/docs/stable/specification/tables/ducklake_data_file, https://ducklake.select/docs/stable/specification/tables/ducklake_delete_file
